//! Amiscara Deck for Linux and Windows: an icon in the tray, a panel and a
//! main window.
//!
//! No logic of its own: the daemon holds the state, `deck-client` follows it.
//! This program passes every change to the panel (event `deck://state`) and
//! the panel's answers back to the daemon. Without a daemon it says so and
//! tries again; the hook program then never holds a request.

#![cfg_attr(windows, windows_subsystem = "windows")]

mod notes;
mod presence;
mod setup;
mod system_notes;
mod tray_icon;

use std::collections::BTreeMap;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use deck_client::Client;
use deck_proto::agent::{Agent, RequestState, Status};
use deck_proto::message::{
    AnswerVia, ApprovalMode, DaemonMessage, Decision, Presence, Settings, UiMessage,
};
use serde::Serialize;
use tauri::image::Image;
use tauri::menu::{Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIcon, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager, PhysicalPosition, WebviewWindow};
use tokio::sync::mpsc;

const RETRY: Duration = Duration::from_secs(2);
/// The menu of the tray gives the focus back late: a panel this young does
/// not hide when it loses the focus, and a click this soon after hiding it
/// (the click that took the focus) does not open it again.
const PANEL_GRACE: Duration = Duration::from_millis(300);
/// Space between the panel and the edge of the screen, in logical pixels.
const PANEL_MARGIN: f64 = 8.0;

/// What the panel shows.
#[derive(Debug, Clone, Serialize)]
struct View {
    connected: bool,
    /// Why there is no connection, for the panel.
    problem: Option<String>,
    /// The settings of the daemon; `None` without a connection.
    settings: Option<Settings>,
    agents: Vec<Agent>,
    /// What today cost on this machine, in millionths of a US dollar.
    today_micro_usd: Option<u64>,
}

impl View {
    fn offline(problem: String) -> Self {
        View {
            connected: false,
            problem: Some(problem),
            settings: None,
            agents: Vec::new(),
            today_micro_usd: None,
        }
    }
}

enum Command {
    Answer {
        request_id: String,
        allow: bool,
        /// An index of the request's `always_allow`: allow from now on.
        always: Option<usize>,
        /// The user saw the full text (panel and window always show it
        /// before "Allow"; a notification only offers it for a short one).
        expanded: bool,
        via: AnswerVia,
    },
    /// The picked options of a question, per question in order.
    Question {
        request_id: String,
        picks: Vec<Vec<usize>>,
        via: AnswerVia,
    },
    /// The position of the switch for approvals.
    Mode(ApprovalMode),
    /// How long the daemon holds a request, in seconds ([`snap_wait`]).
    Wait(u32),
    /// Where the user is, measured by [`watch_presence`].
    Presence(Presence),
}

/// The wait time on the raster of the slider: 30 to 540 seconds in steps of 30.
fn snap_wait(seconds: u32) -> u32 {
    (seconds.clamp(30, 540) + 15) / 30 * 30
}

/// The settings with one change; `None` when nothing changes, so nothing is sent.
fn changed(current: &Settings, edit: impl FnOnce(&mut Settings)) -> Option<Settings> {
    let mut new = current.clone();
    edit(&mut new);
    (new != *current).then_some(new)
}

/// Measure where the user is and pass it on when it changed, and at least
/// every [`presence::HEARTBEAT`].
async fn watch_presence(link: mpsc::UnboundedSender<Command>) {
    let mut sources = presence::Sources::new().await;
    let mut last: Option<Presence> = None;
    let mut sent_at: Option<std::time::Instant> = None;
    loop {
        let now_ms = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| u64::try_from(d.as_millis()).unwrap_or(u64::MAX));
        let current = presence::report(sources.read().await, now_ms);
        let due = sent_at.is_none_or(|t| t.elapsed() >= presence::HEARTBEAT);
        if due || presence::differs(&current, last.as_ref()) {
            if link.send(Command::Presence(current.clone())).is_err() {
                return;
            }
            last = Some(current);
            sent_at = Some(std::time::Instant::now());
        }
        tokio::time::sleep(presence::TICK).await;
    }
}

struct Link(mpsc::UnboundedSender<Command>);

/// The last view, for a panel that loads after it was sent.
#[derive(Default)]
struct Last(std::sync::Mutex<Option<View>>);

/// The current view; `None` before the first contact with the daemon.
#[tauri::command]
fn current(last: tauri::State<'_, Last>) -> Option<View> {
    last.0.lock().ok().and_then(|v| v.clone())
}

/// The texts of the panel in the language of the system (`locale` as the
/// webview reports it), msgid to text. Empty for English.
#[tauri::command]
fn catalog(locale: String) -> BTreeMap<String, String> {
    deck_i18n::catalog(deck_i18n::Language::from_locale(&locale))
}

/// Does Claude Code report to Deck? For the hint in the panel.
#[tauri::command]
async fn hooks_state() -> setup::Hooks {
    tauri::async_runtime::spawn_blocking(setup::hooks)
        .await
        .unwrap_or(setup::Hooks::Unknown)
}

/// Install the hooks in Claude Code, on a click in the panel.
#[tauri::command]
async fn install_hooks() -> Result<(), String> {
    match tauri::async_runtime::spawn_blocking(setup::install_hooks).await {
        Ok(true) => Ok(()),
        _ => Err(deck_i18n::t("Could not install the hooks.")),
    }
}

/// Show the main window, for the link in the panel. The panel goes away: it
/// stays on top and would cover the window.
#[tauri::command]
fn open_main(app: AppHandle) {
    hide_panel(app.clone());
    show(&app, "main");
}

/// Show the settings, for the footer of the panel.
#[tauri::command]
fn open_settings(app: AppHandle) {
    hide_panel(app.clone());
    show(&app, "settings");
}

/// Hide the panel (Esc, or another window opens).
#[tauri::command]
fn hide_panel(app: AppHandle) {
    if let Some(panel) = window(&app, "panel") {
        let _ = panel.hide();
        app.state::<PanelClock>().hidden();
    }
}

#[tauri::command]
fn quit(app: AppHandle) {
    app.exit(0);
}

fn via(window: &tauri::Window) -> AnswerVia {
    if window.label() == "panel" {
        AnswerVia::Panel
    } else {
        AnswerVia::Window
    }
}

fn pass(link: &Link, command: Command) -> Result<(), String> {
    link.0.send(command).map_err(|_| "not connected".to_owned())
}

/// Allow or deny a held request, `always` with a rule Claude Code offered.
/// Only a card shown in full may be allowed: the panel expands a shortened
/// one before it offers "Allow".
#[tauri::command]
fn answer(
    window: tauri::Window,
    link: tauri::State<'_, Link>,
    request_id: String,
    allow: bool,
    always: Option<usize>,
) -> Result<(), String> {
    pass(
        &link,
        Command::Answer {
            request_id,
            allow,
            always,
            expanded: true,
            via: via(&window),
        },
    )
}

/// Answer a question with the picked options.
#[tauri::command]
fn answer_question(
    window: tauri::Window,
    link: tauri::State<'_, Link>,
    request_id: String,
    picks: Vec<Vec<usize>>,
) -> Result<(), String> {
    pass(
        &link,
        Command::Question {
            request_id,
            picks,
            via: via(&window),
        },
    )
}

/// Switch where approvals are answered.
#[tauri::command]
fn set_mode(link: tauri::State<'_, Link>, mode: ApprovalMode) -> Result<(), String> {
    pass(&link, Command::Mode(mode))
}

/// Set how long a request is held.
#[tauri::command]
fn set_wait(link: tauri::State<'_, Link>, seconds: u32) -> Result<(), String> {
    pass(&link, Command::Wait(snap_wait(seconds)))
}

/// What a button of a notification does. "View" and a click on the
/// notification open the panel with the full text of the request.
fn on_note(
    app: &AppHandle,
    link: &mpsc::UnboundedSender<Command>,
    request_id: Option<String>,
    action: Option<notes::Action>,
) {
    let answer = |allow| {
        if let Some(id) = request_id.clone() {
            let _ = link.send(Command::Answer {
                request_id: id,
                allow,
                always: None,
                // Offered only for a request short enough to read there.
                expanded: false,
                via: AnswerVia::Notification,
            });
        }
    };
    match action {
        Some(notes::Action::Allow) => answer(true),
        Some(notes::Action::Deny) => answer(false),
        Some(notes::Action::View) | None => {
            open_panel(app, None);
            if let Some(id) = request_id {
                let _ = app.emit("deck://view", id);
            }
        }
    }
}

/// Show the notification the daemon asked for, or take one back.
fn notify(
    app: &AppHandle,
    notifier: &system_notes::Notifier,
    link: &mpsc::UnboundedSender<Command>,
    client: &Client,
    msg: &DaemonMessage,
) {
    match msg {
        DaemonMessage::Notify {
            agent_id,
            request_id,
            kind,
        } => {
            let Some(agent) = client.state().agents.get(agent_id) else {
                return;
            };
            let Some(note) = notes::make(agent, *kind, request_id.as_deref()) else {
                return;
            };
            let app = app.clone();
            let link = link.clone();
            let request = note.request_id.clone();
            notifier.show(
                note,
                Arc::new(move |action| on_note(&app, &link, request.clone(), action)),
            );
        }
        DaemonMessage::Withdraw { request_id } => notifier.withdraw(request_id),
        _ => {}
    }
}

/// The agents that wait for an answer, in Deck or in the terminal.
fn waiting(agents: &[Agent]) -> usize {
    agents
        .iter()
        .filter(|a| a.status == Status::Blocked)
        .count()
}

/// Waiting first, then working, then the rest; newest change first.
fn sorted(agents: impl Iterator<Item = Agent>) -> Vec<Agent> {
    let rank = |a: &Agent| match (&a.request, a.status) {
        (Some(r), _) if r.state == RequestState::Held => 0,
        (_, Status::Blocked) => 1,
        (_, Status::Working) => 2,
        (_, Status::Error) => 3,
        (_, Status::Done) => 4,
        (_, Status::Idle) => 5,
        (_, Status::Exited) => 6,
    };
    let mut list: Vec<Agent> = agents.collect();
    list.sort_by(|a, b| {
        rank(a)
            .cmp(&rank(b))
            .then(b.status_since_ms.cmp(&a.status_since_ms))
    });
    list
}

fn publish(app: &AppHandle, view: View) {
    let n = waiting(&view.agents);
    if let Some(tray) = app.tray_by_id("deck") {
        update_tray(&tray, n, view.connected);
    }
    if let Ok(mut last) = app.state::<Last>().0.lock() {
        *last = Some(view.clone());
    }
    let _ = app.emit("deck://state", view);
}

fn tray_image(waiting: bool) -> Image<'static> {
    Image::new_owned(tray_icon::rgba(waiting), tray_icon::SIZE, tray_icon::SIZE)
}

fn update_tray(tray: &TrayIcon, waiting: usize, connected: bool) {
    let _ = tray.set_icon(Some(tray_image(waiting > 0)));
    let tip = if !connected {
        deck_i18n::t("No daemon reachable. Start it with amiscara-deckd.")
    } else if waiting == 0 {
        format!("Amiscara Deck · {}", deck_i18n::t("Nobody is waiting."))
    } else if waiting == 1 {
        deck_i18n::t("Amiscara Deck, one agent waiting")
    } else {
        deck_i18n::t_with(
            "Amiscara Deck, {n} agents waiting",
            &[("n", &waiting.to_string())],
        )
    };
    let _ = tray.set_tooltip(Some(&tip));
}

/// Follow the daemon for as long as the program runs.
async fn follow(
    app: AppHandle,
    link: mpsc::UnboundedSender<Command>,
    mut commands: mpsc::UnboundedReceiver<Command>,
) {
    let notifier = system_notes::Notifier::new(&app.config().identifier);
    // A package sets up its daemon once, when none answers.
    let mut tried_setup = false;
    // The last presence: a new daemon hears it at once.
    let mut presence: Option<Presence> = None;
    loop {
        let Some(socket) = deck_proto::paths::default_socket() else {
            publish(&app, View::offline(deck_i18n::t("No data folder found.")));
            return;
        };
        match Client::connect(&socket, "Amiscara Deck (desktop)").await {
            Ok(mut client) => {
                let view = |c: &Client| View {
                    connected: true,
                    problem: None,
                    settings: Some(c.state().settings.clone()),
                    agents: sorted(c.state().agents.values().cloned()),
                    today_micro_usd: c.state().today_micro_usd,
                };
                publish(&app, view(&client));
                // What was asked while there was no daemon is out of date;
                // only the presence counts.
                while let Ok(cmd) = commands.try_recv() {
                    if let Command::Presence(p) = cmd {
                        presence = Some(p);
                    }
                }
                if let Some(p) = &presence {
                    // A broken connection shows in the next read.
                    let _ = client.send(&UiMessage::Presence(p.clone())).await;
                }
                // The settings last sent, until the daemon confirms them: a
                // second change right after the first builds on it, not on
                // the older state.
                let mut sent: Option<Settings> = None;
                loop {
                    tokio::select! {
                        msg = client.next() => match msg {
                            Ok(msg) => {
                                // Only the confirmation of the last change ends it.
                                if let DaemonMessage::SettingsChanged(s) = &msg
                                    && sent.as_ref() == Some(s)
                                {
                                    sent = None;
                                }
                                publish(&app, view(&client));
                                notify(&app, &notifier, &link, &client, &msg);
                            }
                            Err(_) => break,
                        },
                        cmd = commands.recv() => match cmd {
                            Some(Command::Answer { request_id, allow, always, expanded, via }) => {
                                let decision = if allow {
                                    Decision::Allow { always, expanded }
                                } else {
                                    Decision::Deny { message: None }
                                };
                                if client.answer(&request_id, decision, via).await.is_err() {
                                    break;
                                }
                            }
                            Some(Command::Question { request_id, picks, via }) => {
                                let decision = Decision::Answer { picks };
                                if client.answer(&request_id, decision, via).await.is_err() {
                                    break;
                                }
                            }
                            Some(Command::Mode(mode)) => {
                                let base = sent.as_ref().unwrap_or(&client.state().settings);
                                if let Some(new) = changed(base, |s| s.mode = mode) {
                                    sent = Some(new.clone());
                                    if client.send(&UiMessage::SetSettings(new)).await.is_err() {
                                        break;
                                    }
                                }
                            }
                            Some(Command::Wait(secs)) => {
                                let base = sent.as_ref().unwrap_or(&client.state().settings);
                                if let Some(new) = changed(base, |s| s.wait_secs = secs) {
                                    sent = Some(new.clone());
                                    if client.send(&UiMessage::SetSettings(new)).await.is_err() {
                                        break;
                                    }
                                }
                            }
                            Some(Command::Presence(p)) => {
                                let sent = client.send(&UiMessage::Presence(p.clone())).await;
                                presence = Some(p);
                                if sent.is_err() {
                                    break;
                                }
                            }
                            None => return,
                        },
                    }
                }
                publish(
                    &app,
                    View::offline(deck_i18n::t("The daemon closed the connection.")),
                );
            }
            Err(deck_client::Error::NoDaemon(_)) if !tried_setup => {
                tried_setup = true;
                if tauri::async_runtime::spawn_blocking(setup::install_daemon)
                    .await
                    .unwrap_or(false)
                {
                    // Started: connect at once.
                    continue;
                }
                publish(
                    &app,
                    View::offline(deck_i18n::t(
                        "No daemon reachable. Start it with amiscara-deckd.",
                    )),
                );
            }
            Err(e) => publish(
                &app,
                View::offline(match e {
                    deck_client::Error::NoDaemon(_) => {
                        deck_i18n::t("No daemon reachable. Start it with amiscara-deckd.")
                    }
                    other => other.to_string(),
                }),
            ),
        }
        tokio::time::sleep(RETRY).await;
    }
}

fn window(app: &AppHandle, label: &str) -> Option<WebviewWindow> {
    app.get_webview_window(label)
}

fn show(app: &AppHandle, label: &str) {
    if let Some(w) = window(app, label) {
        let _ = w.unminimize();
        let _ = w.show();
        let _ = w.set_focus();
    }
}

/// When the panel was last shown and hidden, for [`PANEL_GRACE`], and the
/// click it was placed at.
#[derive(Default)]
struct PanelClock(
    Mutex<(Option<Instant>, Option<Instant>)>,
    Mutex<Option<Anchor>>,
);

/// Where the panel was opened: the click on the symbol, or the pointer.
#[derive(Clone, Copy)]
struct Anchor {
    point: PhysicalPosition<f64>,
    click: bool,
}

impl PanelClock {
    fn set_anchor(&self, anchor: Option<Anchor>) {
        if let Ok(mut a) = self.1.lock() {
            *a = anchor;
        }
    }

    fn anchor(&self) -> Option<Anchor> {
        self.1.lock().ok().and_then(|a| *a)
    }

    fn shown(&self) {
        if let Ok(mut c) = self.0.lock() {
            c.0 = Some(Instant::now());
        }
    }

    fn hidden(&self) {
        if let Ok(mut c) = self.0.lock() {
            c.1 = Some(Instant::now());
        }
    }

    fn just_shown(&self) -> bool {
        self.0
            .lock()
            .ok()
            .and_then(|c| c.0)
            .is_some_and(|t| t.elapsed() < PANEL_GRACE)
    }

    fn just_hidden(&self) -> bool {
        self.0
            .lock()
            .ok()
            .and_then(|c| c.1)
            .is_some_and(|t| t.elapsed() < PANEL_GRACE)
    }
}

/// Where the panel goes in the work area `(x, y, width, height)`: above the
/// click on the symbol, or without one at the top right.
fn panel_place(
    area: (i32, i32, i32, i32),
    panel: (i32, i32),
    margin: i32,
    click: Option<(i32, i32)>,
) -> (i32, i32) {
    let (ax, ay, aw, ah) = area;
    let (pw, ph) = panel;
    let right = ax + aw - pw - margin;
    let bottom = ay + ah - ph - margin;
    match click {
        Some((cx, cy)) => (
            (cx - pw / 2).min(right).max(ax + margin),
            (cy - ph - margin).min(bottom).max(ay + margin),
        ),
        None => (right.max(ax + margin), ay + margin),
    }
}

/// On Windows above the click on the symbol, elsewhere at the top right of the
/// screen under the pointer. Nothing when the system does not tell; Wayland
/// places windows itself.
fn place_panel(app: &AppHandle, panel: &WebviewWindow, anchor: Anchor) {
    let point = anchor.point;
    let Ok(Some(monitor)) = app.monitor_from_point(point.x, point.y) else {
        return;
    };
    let Ok(size) = panel.outer_size() else {
        return;
    };
    let area = monitor.work_area();
    let to_i32 = |n: u32| i32::try_from(n).unwrap_or(i32::MAX);
    let margin = (PANEL_MARGIN * monitor.scale_factor()).round() as i32;
    let (x, y) = panel_place(
        (
            area.position.x,
            area.position.y,
            to_i32(area.size.width),
            to_i32(area.size.height),
        ),
        (to_i32(size.width), to_i32(size.height)),
        margin,
        (anchor.click && cfg!(windows)).then(|| (point.x.round() as i32, point.y.round() as i32)),
    );
    let _ = panel.set_position(PhysicalPosition::new(x, y));
}

/// Show the panel at its place; `click` is where the symbol was clicked.
fn open_panel(app: &AppHandle, click: Option<PhysicalPosition<f64>>) {
    let Some(w) = window(app, "panel") else {
        return;
    };
    // The screen it opens on stays its screen until it opens again.
    let anchor = match click {
        Some(point) => Some(Anchor { point, click: true }),
        None => app.cursor_position().ok().map(|point| Anchor {
            point,
            click: false,
        }),
    };
    app.state::<PanelClock>().set_anchor(anchor);
    if let Some(anchor) = anchor {
        place_panel(app, &w, anchor);
    }
    app.state::<PanelClock>().shown();
    show(app, "panel");
}

fn toggle_panel(app: &AppHandle, click: Option<PhysicalPosition<f64>>) {
    let Some(w) = window(app, "panel") else {
        return;
    };
    if w.is_visible().unwrap_or(false) {
        hide_panel(app.clone());
    } else if !app.state::<PanelClock>().just_hidden() {
        open_panel(app, click);
    }
}

fn main() {
    let (tx, rx) = mpsc::unbounded_channel();
    let link = tx.clone();
    let result = tauri::Builder::default()
        .manage(Link(tx))
        .manage(Last::default())
        .manage(PanelClock::default())
        .invoke_handler(tauri::generate_handler![
            catalog,
            answer,
            answer_question,
            set_mode,
            set_wait,
            current,
            open_main,
            open_settings,
            hide_panel,
            quit,
            hooks_state,
            install_hooks
        ])
        .setup(move |app| {
            let item =
                |id: &str, text: String| MenuItem::with_id(app, id, text, true, None::<&str>);
            let open = item("open", deck_i18n::t("Open panel"))?;
            let main_window = item("main", deck_i18n::t("Open window"))?;
            let settings = item("settings", deck_i18n::t("Settings …"))?;
            let quit = item("quit", deck_i18n::t("Quit Amiscara Deck"))?;
            let line = PredefinedMenuItem::separator(app)?;
            let menu = Menu::with_items(app, &[&open, &main_window, &settings, &line, &quit])?;
            let tray = TrayIconBuilder::with_id("deck")
                .icon(tray_image(false))
                .menu(&menu)
                // Left click opens the panel where the system reports it
                // (Windows); the menu works everywhere, also on Linux.
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "open" => toggle_panel(app, None),
                    "main" => open_main(app.clone()),
                    "settings" => open_settings(app.clone()),
                    "quit" => app.exit(0),
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        position,
                        ..
                    } = event
                    {
                        toggle_panel(tray.app_handle(), Some(position));
                    }
                })
                .build(app)?;
            update_tray(&tray, 0, false);
            if let Some(w) = window(app.handle(), "settings") {
                let _ = w.set_title(&format!("Amiscara Deck · {}", deck_i18n::t("Settings")));
            }
            // Closing a window hides it; the program stays in the tray.
            for label in ["panel", "main", "settings"] {
                if let Some(w) = window(app.handle(), label) {
                    let hide = w.clone();
                    w.on_window_event(move |e| {
                        if let tauri::WindowEvent::CloseRequested { api, .. } = e {
                            api.prevent_close();
                            let _ = hide.hide();
                        }
                    });
                }
            }
            // The panel goes away with a click beside it, as under the menu bar.
            if let Some(w) = window(app.handle(), "panel") {
                let app = app.handle().clone();
                w.on_window_event(move |e| match e {
                    tauri::WindowEvent::Focused(false) => {
                        if app.state::<PanelClock>().just_shown() {
                            // The menu of the tray took the focus back late:
                            // take it again, so a click beside it still counts.
                            if let Some(panel) = window(&app, "panel") {
                                let _ = panel.set_focus();
                            }
                        } else {
                            hide_panel(app.clone());
                        }
                    }
                    // The content changed its size: keep the panel at its place
                    // (on Windows its bottom stays above the symbol).
                    tauri::WindowEvent::Resized(_) => {
                        if let Some(panel) = window(&app, "panel")
                            && panel.is_visible().unwrap_or(false)
                            && let Some(at) = app.state::<PanelClock>().anchor()
                        {
                            place_panel(&app, &panel, at);
                        }
                    }
                    _ => {}
                });
            }
            // Started by the user: show the panel. A start at login passes
            // `--hidden` and stays in the tray.
            if !std::env::args().any(|a| a == "--hidden") {
                open_panel(app.handle(), None);
            }
            tauri::async_runtime::spawn(watch_presence(link.clone()));
            tauri::async_runtime::spawn(follow(app.handle().clone(), link, rx));
            Ok(())
        })
        .run(tauri::generate_context!());
    if let Err(e) = result {
        eprintln!("amiscara-deck-desktop: {e}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn agent(id: &str, status: Status, since: u64) -> Agent {
        serde_json::from_value(serde_json::json!({
            "id": id, "host": "h", "tool": "claude", "cwd": null, "project": null,
            "branch": null, "title": null, "status": status, "paused": false,
            "status_since_ms": since, "activity": null, "last_prompt": null,
            "context": null, "turns": null, "subagents": 0,
            "location": {"kind": "unknown"}, "request": null
        }))
        .expect("agent")
    }

    #[test]
    fn working_comes_before_idle_and_newer_before_older() {
        let list = sorted(
            [
                agent("idle", Status::Idle, 5),
                agent("old", Status::Working, 1),
                agent("new", Status::Working, 9),
            ]
            .into_iter(),
        );
        let ids: Vec<&str> = list.iter().map(|a| a.id.as_str()).collect();
        assert_eq!(ids, ["new", "old", "idle"]);
        assert_eq!(waiting(&list), 0);
        assert_eq!(waiting(&[agent("w", Status::Blocked, 1)]), 1);
    }

    #[test]
    fn the_wait_time_lies_on_the_raster_of_the_slider() {
        assert_eq!(snap_wait(0), 30);
        assert_eq!(snap_wait(30), 30);
        assert_eq!(snap_wait(44), 30);
        assert_eq!(snap_wait(45), 60);
        assert_eq!(snap_wait(120), 120);
        assert_eq!(snap_wait(539), 540);
        assert_eq!(snap_wait(10_000), 540);
    }

    #[test]
    fn only_a_change_is_sent() {
        let now = Settings::default();
        assert_eq!(changed(&now, |s| s.mode = now.mode), None);
        let new = changed(&now, |s| s.mode = ApprovalMode::Terminal);
        assert_eq!(new.map(|s| s.mode), Some(ApprovalMode::Terminal));
        let new = changed(&now, |s| s.wait_secs = 300);
        assert_eq!(new.map(|s| (s.mode, s.wait_secs)), Some((now.mode, 300)));
    }

    #[test]
    fn the_panel_stays_inside_the_work_area() {
        // Linux: top right, with the margin.
        assert_eq!(
            panel_place((0, 30, 1920, 1050), (380, 500), 8, None),
            (1532, 38)
        );
        // Windows: above the click, moved in from the right edge.
        assert_eq!(
            panel_place((0, 0, 1920, 1040), (380, 500), 8, Some((1900, 1060))),
            (1532, 532)
        );
        // Wider than the screen: from the left edge.
        assert_eq!(
            panel_place((100, 0, 300, 400), (380, 500), 8, Some((200, 390))),
            (108, 8)
        );
    }
}
