# Amiscara Deck

[![macOS 27+](https://img.shields.io/badge/macOS-27%2B-000000?logo=apple&logoColor=white)](#voraussetzungen)
[![Swift 6](https://img.shields.io/badge/Swift-6-F05138?logo=swift&logoColor=white)](apps/AmiscaraDeck)
[![Rust](https://img.shields.io/badge/Rust-2024-000000?logo=rust&logoColor=white)](crates)
[![Release](https://img.shields.io/github/v/release/toolwerk/amiscara-deck?color=blue)](https://github.com/toolwerk/amiscara-deck/releases/latest)
[![Lizenz: MIT oder Apache 2.0](https://img.shields.io/badge/Lizenz-MIT%20oder%20Apache%202.0-blue)](#lizenz)

**Deutsch** · [English](README.en.md)

Ein Menüleisten-Werkzeug für den Mac. Es zeigt alle KI-Coding-Agenten auf Ihrem Rechner und nimmt ihre Freigaben und Fragen an, egal in welchem Terminal sie laufen.

> Amiscara Deck ist ein inoffizielles Projekt. Es steht in keiner Verbindung zu Anthropic oder OpenAI. Claude Code und Codex sind Produkte der jeweiligen Anbieter.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/images/panel-hell.png">
    <img src="docs/images/panel.png" width="420" alt="Das Panel unter dem Menüleisten-Symbol: ein Agent wartet auf Freigabe, zwei arbeiten, einer ist fertig">
  </picture>
</p>

Die App spricht Deutsch oder Englisch, je nach Sprache von macOS. Eine eigene Sprache nur für Deck stellen Sie in den Systemeinstellungen unter Allgemein, Sprache & Region, Apps ein. Alle Bilder zeigen erfundene Beispieldaten.

## Inhalt

- [Wofür es gedacht ist](#wofür-es-gedacht-ist)
- [Installieren und einrichten](#installieren-und-einrichten)
- [Das Symbol und das Panel](#das-symbol-und-das-panel)
- [Wo Sie antworten: der Schalter](#wo-sie-antworten-der-schalter)
- [Freigaben beantworten](#freigaben-beantworten)
- [Fragen beantworten](#fragen-beantworten)
- [Aufmerksam machen](#aufmerksam-machen)
- [Das Fenster](#das-fenster)
- [Codex](#codex)
- [Andere Rechner](#andere-rechner)
- [Linux](#linux)
- [Windows](#windows)
- [Oberfläche für Linux und Windows](#oberfläche-für-linux-und-windows)
- [Befehlszeile](#befehlszeile)
- [Updates](#updates)
- [Sicherheit und Datenschutz](#sicherheit-und-datenschutz)
- [Wenn etwas nicht geht](#wenn-etwas-nicht-geht)
- [Entfernen](#entfernen)
- [Entwickeln](#entwickeln)

## Wofür es gedacht ist

Bei mehreren Agenten gleichzeitig passiert es schnell: Einer wartet seit zehn Minuten auf ein Ja, und niemand hat es gesehen. Er läuft in einem anderen Fenster, in einem anderen Terminal oder auf einem anderen Rechner. Dafür gibt es Amiscara Deck.

- **Überblick.** Wer arbeitet, wer wartet, wer ist fertig. Mit Projekt, Zweig, aktueller Tätigkeit, Kontextfüllung und geschätzten Kosten.
- **Antworten ohne Suchen.** Freigaben und Fragen beantworten Sie im Panel, im Fenster oder in der Mitteilung.
- **Melden nur, wenn nötig.** In der Automatik schweigt Deck, solange Sie am Terminal sitzen.

Deck startet keine Agenten und ersetzt kein Terminal. Bei Claude Code bleibt der Dialog im Terminal immer da. Wer zuerst antwortet, zählt. Bei Codex ist das anders, siehe [Codex](#codex).

## Installieren und einrichten

### Voraussetzungen

- macOS 27 auf Apple Silicon
- Claude Code ab 2.1.331 (ältere Versionen sind ungeprüft)
- Codex ist optional, siehe [Codex](#codex)

### Installieren

Laden Sie das Zip der [neuesten Version](https://github.com/toolwerk/amiscara-deck/releases/latest) und entpacken Sie es. Die App ist signiert und von Apple notarisiert. Wer lieber [selbst baut](#entwickeln), findet unten den Weg.

### Einrichten

1. Die App nach `/Applications` legen, bevor Sie etwas einbauen. Die Einträge in Claude Code nennen den Pfad eines Programms innerhalb der App.
2. Die App starten. Sie hat kein Symbol im Dock, nur eines in der Menüleiste.
3. Im Panel auf "Einstellungen" und unter "Claude Code" auf "Einbauen".
4. Mitteilungen erlauben, wenn macOS fragt.
5. Auf Wunsch "Beim Anmelden starten" einschalten.

Laufende Sitzungen erscheinen beim nächsten Ereignis, neue sofort.

<p align="center">
  <img src="docs/images/einstellungen-werkzeuge.png" width="520" alt="Einstellungen: die Hooks für Claude Code und Codex sind eingebaut">
</p>

Beim Einbauen ergänzt Deck nur seine eigenen Einträge in `~/.claude/settings.json`. Einträge anderer Programme bleiben, wie sie sind. Vor jeder Änderung entsteht daneben eine Sicherung (`settings.json.deck-….bak`), die letzten fünf bleiben erhalten. "Ausbauen" entfernt die Einträge wieder.

Für einen weiteren Konfigurationsordner (zum Beispiel bei Nutzung von `CLAUDE_CONFIG_DIR`) wähle unter „Claude Code“ **Profil hinzufügen …** und baue die Hooks für dieses Profil ein. Rückfragen und Freigaben aus allen eingebundenen Profilen erscheinen in derselben Deck-Instanz.

## Das Symbol und das Panel

Das Symbol in der Menüleiste zeigt, ob jemand auf Sie wartet. Die Zahl daneben lässt sich abschalten.

<p align="center">
  <img src="docs/images/symbol.png" width="345" alt="Das Menüleisten-Symbol in drei Zuständen: ruhig, jemand wartet, drei warten">
</p>

- **Linksklick** öffnet das Panel.
- **Rechtsklick** öffnet ein Menü: Fenster öffnen, Einstellungen, nach Updates suchen, beenden.

Im Panel steht oben, wer auf Sie wartet. Jeder Zustand hat neben der Farbe eine eigene Form:

| Zeichen | Zustand |
|---|---|
| gefülltes oranges Quadrat | wartet auf Sie |
| gestricheltes oranges Quadrat | wartet im Terminal, Deck hält die Anfrage nicht |
| blauer Punkt | arbeitet |
| grüner Ring | fertig |
| Raute | Fehler |
| Strich | ohne Auftrag |
| blasser Ring | beendet |

## Wo Sie antworten: der Schalter

| Stellung | Verhalten |
|---|---|
| **Im Deck** | Deck meldet sich bei jeder Freigabe. |
| **Automatik** | Deck meldet sich nur, wenn Sie nicht am Terminal sind. Voreinstellung. |
| **Im Terminal** | Deck hält nichts und meldet nichts. Antworten gibt es nur im Terminal. |

In der Automatik gilt: Deck meldet sich, wenn der Bildschirm gesperrt ist, Sie länger als 2 Minuten nichts getan haben, ein anderes Programm vorn ist als das Terminal des Agenten oder tmux dessen Ausschnitt gerade nicht zeigt.

Die **Wartezeit** (30 Sekunden bis 9 Minuten, voreingestellt 2 Minuten) bestimmt, wie lange Deck eine Anfrage hält. Danach bleibt sie im Terminal.

<p align="center">
  <img src="docs/images/einstellungen-freigaben.png" width="520" alt="Einstellungen: Schalter, Wartezeit und die zusätzlichen Signale">
</p>

## Freigaben beantworten

<p align="center">
  <img src="docs/images/karte-freigabe.png" width="420" alt="Karte mit einer Freigabe: Befehl, Erlauben, Ablehnen und Immer erlauben">
</p>

- **Erlauben** und **Ablehnen** wirken sofort. Der Dialog im Terminal verschwindet von selbst.
- **Immer erlauben** steht klein darunter. Dort lesen Sie vorher, welche Regel entsteht und wo sie gilt. Eine weite Regel (für alle im Repo oder für alle Projekte) ist farbig hervorgehoben.

### Gekürzte Anfragen

Ist eine Anfrage zu lang für die Karte, gibt es zuerst nur **Ansehen** und **Ablehnen**. Erlauben können Sie erst, nachdem der ganze Text gezeigt wurde.

<p align="center">
  <img src="docs/images/karte-gekuerzt.png" width="420" alt="Gekürzte Karte mit Ansehen und Ablehnen">
  <img src="docs/images/karte-aufgeklappt.png" width="420" alt="Aufgeklappte Karte mit dem ganzen Befehl und weiteren Angaben">
</p>

Unter "Weitere Angaben" steht alles, was der Aufruf sonst noch verlangt, zum Beispiel ein Befehl ohne Sandbox. Unsichtbare Zeichen werden sichtbar gemacht.

### Wenn die Zeit abgelaufen ist

<p align="center">
  <img src="docs/images/karte-terminal.png" width="420" alt="Karte einer Anfrage, die im Terminal wartet">
</p>

Dann zeigt Deck nur noch, dass der Agent wartet. Sie antworten im Terminal.

## Fragen beantworten

Stellt ein Agent eine Frage mit Auswahl, beantworten Sie sie direkt auf der Karte.

<p align="center">
  <img src="docs/images/karte-frage.png" width="420" alt="Karte mit einer Frage des Agenten und drei Antworten">
</p>

- Mehrere Fragen kommen nacheinander, mit "Weiter" und "Zurück".
- "Antworten" schickt alles an den Agenten.
- Eine eigene Antwort in Worten tippen Sie im Programm, in dem der Agent läuft.

Pläne zur Freigabe beantwortet Deck nicht. Die bleiben im Programm des Agenten.

## Aufmerksam machen

Grundlage ist die **Mitteilung** von macOS. Eine Freigabe hat dort die Knöpfe "Erlauben" und "Ablehnen". Eine gekürzte hat "Ansehen" und "Ablehnen", eine Frage nur "Ansehen". Sind Mitteilungen ausgeschaltet, sagt Deck das und führt zur richtigen Systemeinstellung.

Wenn das nicht reicht, schalten Sie in den Einstellungen mehr dazu:

- ein schwebendes Fenster, das die Tastatur nicht wegnimmt
- einen Ton
- eine Erinnerung nach 1 Minute
- die Zahl der Wartenden am Symbol (voreingestellt an)
- ein pulsierendes Symbol

<p align="center">
  <img src="docs/images/fenster-rueckfrage.png" width="420" alt="Das schwebende Fenster mit einer wartenden Freigabe">
</p>

Fenster, Ton und Erinnerung kommen nur dann, wenn Deck auch eine Mitteilung schicken würde.

### Still bleiben in einem Fokus

Von sich aus erkennt Deck keinen Fokus. Soll Deck zum Beispiel bei "Nicht stören" schweigen:

1. In den Systemeinstellungen den Fokus öffnen.
2. "Filter hinzufügen" wählen, dann "Amiscara Deck".
3. "Still bleiben" einschalten.

Die Karten im Panel bleiben sichtbar.

## Das Fenster

"Fenster öffnen" zeigt alle Agenten nebeneinander, mit Filter nach Zustand. Rechts stehen die Einzelheiten des gewählten Agenten: offene Anfrage, letzter Auftrag, Kennzahlen und Verlauf.

![Das Fenster mit sechs Agenten auf zwei Rechnern und der Spalte mit Einzelheiten](docs/images/fenster.png)

### Schriftgröße

In den Einstellungen unter "Darstellung" wählen Sie die Schriftgröße: Klein, Normal, Groß oder Sehr groß. Sie gilt für Panel, Fenster, schwebendes Fenster und Einstellungen. Panel und Fenster werden dabei breiter. Im Fenster geht es auch mit ⌘+, ⌘- und ⌘0. Mitteilungen, das Menü am Symbol und das Symbol selbst bleiben gleich.

### Kontext und Kosten

- Die **Kontextfüllung** liest Deck aus dem Protokoll der Sitzung.
- Die **Kosten** sind die Schätzung von Claude Code, je Sitzung und als Summe für heute. Sie sind keine Abrechnung.

Kennt Deck ein Modell noch nicht, rechnet es mit 200.000 Tokens. Die richtige Größe tragen Sie in `~/Library/Application Support/Amiscara Deck/context-windows.json` ein. Der Schlüssel ist ein Teil des Modellnamens:

```json
{ "mein-modell": 500000 }
```

## Codex

Deck zeigt Codex-Sitzungen an. Geprüft ist Codex CLI 0.171.0: Projekt, Zweig, Auftrag, Tätigkeit und Status stimmen, auch nach dem Beenden und Fortsetzen einer Sitzung. Codex meldet eine Sitzung erst mit dem ersten Auftrag, vorher zeigt Deck sie nicht.

1. In den Einstellungen unter "Codex" auf "Einbauen". Der Abschnitt erscheint, wenn Codex installiert ist.
2. In Codex einmal `/hooks` aufrufen und die Einträge bestätigen.

**Freigaben für Codex** sind ausgeschaltet und lassen sich zuschalten. Dabei gibt es einen Unterschied: Codex zeigt seinen Dialog erst, wenn Deck die Anfrage freigibt. Deck hält sie deshalb nur, wenn es auch eine Mitteilung zeigen würde, und gibt sie frei, sobald Sie wieder am Terminal sind. "Immer erlauben" gibt es bei Codex nicht.

## Andere Rechner

Deck zeigt auch die Agenten anderer Rechner und beantwortet deren Anfragen. Die Verbindung läuft über SSH. Es wird kein Netzwerk-Port geöffnet.

Auf dem anderen Rechner läuft der Dienst von Deck, und die Hooks sind dort eingebaut:

- **Mac:** die App installieren und wie oben einrichten. Unter Systemeinstellungen, Allgemein, Teilen die "Entfernte Anmeldung" einschalten. Die App muss dort laufen, am besten mit "Beim Anmelden starten".
- **Linux:** wie unter [Linux](#linux) einrichten. Als zweiter Rechner noch nicht geprüft.

Dann auf Ihrem Mac in den Einstellungen unter "Andere Rechner" den Rechner hinzufügen:

| Feld | Bedeutung |
|---|---|
| Name | steht auf den Karten |
| Host, Benutzer, Port | wie bei `ssh` |
| Schlüsseldatei | leer: Deck nutzt den SSH-Agenten |
| Socket dort | leer: der übliche Ort |

Kennt Ihr Mac den Schlüssel des Rechners noch nicht, zeigt Deck den Fingerabdruck und wartet auf Ihr Ja. Ändert sich der Schlüssel später, verbindet Deck nicht.

Deck startet den Dienst auf dem anderen Rechner nicht selbst. Läuft er dort nicht, sagt Deck das in den Einstellungen und nennt den nächsten Schritt. Sobald der Dienst läuft, verbindet Deck von selbst. Genauso nennt Deck eine abgelehnte Anmeldung, einen nicht nutzbaren Schlüssel und einen Rechner, der nicht antwortet.

## Linux

Dienst, Hook-Programm und Befehlszeile laufen unter Linux. Eine erste Oberfläche gibt es auch, siehe [Oberfläche für Linux und Windows](#oberfläche-für-linux-und-windows). Ihr Mac kann außerdem die Agenten des Linux-Rechners zeigen und deren Anfragen beantworten (siehe [Andere Rechner](#andere-rechner)).

Das Paket für x86_64 oder aarch64 entpacken und einrichten:

```sh
tar xzf amiscara-deck-<Version>-linux-x86_64.tar.gz
cd amiscara-deck-<Version>-linux-x86_64
./install.sh
```

`install.sh` legt die drei Programme nach `~/.local/bin`, baut die Hooks in `~/.claude/settings.json` ein und richtet den Dienst als systemd-Benutzereinheit ein. Er startet damit sofort und bei jeder Anmeldung. Die Programme sind statisch gebaut und laufen auf jeder Distribution mit systemd.

Ohne verbundene Oberfläche hält Deck keine Anfrage, Claude Code zeigt dann wie gewohnt seinen Dialog. Was die Agenten gerade tun, zeigt `amiscara-deck watch` in einem zweiten Terminal.

Der Dienst schreibt ins Journal (`journalctl --user -u amiscara-deckd`). `./install.sh --uninstall` baut Hooks und Dienst wieder aus.

Das Paket selbst bauen, auf macOS oder Linux mit Docker oder Podman:

```sh
scripts/package-linux.sh
```

Die Archive liegen danach in `dist/`.

## Windows

Unter Windows ist Deck ganz am Anfang. Dienst, Hook-Programm und Befehlszeile laufen, dazu eine erste [Oberfläche](#oberfläche-für-linux-und-windows). Dienst und Hook-Programm sprechen über eine Named Pipe, die nur Ihr Benutzer öffnen kann.

Das Paket entpacken und in PowerShell einrichten:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

`install.ps1` legt die Programme nach `%LOCALAPPDATA%\Programs\Amiscara Deck`, baut die Hooks in `%USERPROFILE%\.claude\settings.json` ein und trägt den Dienst für den Start beim Anmelden ein (Run-Schlüssel Ihres Benutzers, ohne Administratorrechte). Er startet sofort und ohne Fenster, seine Meldungen stehen in `deckd.log` im Datenordner `%LOCALAPPDATA%\Amiscara Deck`. `install.ps1 -Uninstall` baut Hooks und Start beim Anmelden aus und beendet den Dienst.

Den Dienst nicht als Administrator starten: Dann kann das Hook-Programm ihn nicht erreichen, und Claude Code zeigt seinen normalen Dialog.

Läuft Claude Code in WSL, baut `install.ps1 -Wsl` die Hooks auch dort ein (in der Standard-Distribution, eine andere mit `-Distro <Name>`). Sie rufen das Hook-Programm von Windows über `/mnt/c` auf, das den Dienst unter Windows erreicht. Zweig und Terminal erkennt Deck für Agenten in WSL nicht.

Das Paket selbst bauen, auf macOS oder Linux mit Docker oder Podman:

```sh
scripts/package-windows.sh
```

## Oberfläche für Linux und Windows

Die Oberfläche sieht aus und bedient sich wie die Mac-App: gleiche Farben, gleiche Formen je Zustand, Hell und Dunkel nach dem System. Das Symbol in der Leiste zeigt vier graue Kacheln, wartet ein Agent, wird die Kachel oben rechts bernsteinfarben. Das Panel listet die Agenten als Karten, wartende stehen oben mit **Erlauben** und **Ablehnen**. Lange Anfragen zeigen erst **Ansehen**, wie auf dem Mac. Bietet Claude Code eine Regel an, steht darunter **Immer erlauben** mit der Datei, in die sie kommt. Fragen eines Agenten beantworten Sie direkt in der Karte. Pläne beantworten Sie weiter dort, wo der Agent läuft.

Oben im Panel stellen Sie ein, wo Freigaben beantwortet werden: **Im Deck**, **Automatik** oder **Im Terminal**. Unten führen **Einstellungen**, **Fenster öffnen** und **Beenden** weiter. In den Einstellungen stehen die Schriftgröße in vier Stufen, der Umschalter mit der Wartezeit für Anfragen und der Zustand von Claude Code. Im Hauptfenster ändern Strg+, Strg- und Strg0 die Schriftgröße.

Wartet ein Agent, kommt eine Mitteilung. Wann, entscheidet der Dienst wie auf dem Mac. Ist die Anfrage kurz, stehen in der Mitteilung **Erlauben** und **Ablehnen**. Bei einer langen Anfrage steht dort **Ansehen**, das Panel öffnet sich dann mit dem ganzen Text. Unter Windows bleibt die Mitteilung stehen, bis Sie antworten. Unter Linux hängen die Knöpfe vom Desktop ab: GNOME und KDE zeigen sie. Ohne Knöpfe öffnet ein Klick auf die Mitteilung das Panel.

Das Hauptfenster öffnen Sie über **Fenster öffnen** unten im Panel oder im Menü am Symbol. Es zeigt die Agenten als ganze Karten samt Anfrage mit einem Filter nach Status und die geschätzten Kosten des Tages. Rechts steht zum gewählten Agenten die Anfrage, der letzte Auftrag, Kennzahlen wie Kontext und Züge und der Verlauf.

Installieren: unter Windows mit dem Setup (`Amiscara Deck_<Version>_x64-setup.exe`), unter Linux mit dem deb-Paket (`sudo apt install "./Amiscara Deck_<Version>_amd64.deb"`) oder als AppImage. Dienst, Hook-Programm und Befehlszeile sind dabei, die Pakete aus [Linux](#linux) und [Windows](#windows) brauchen Sie dann nicht. Beim ersten Start richtet die Oberfläche den Dienst ein, er startet ab dann bei jeder Anmeldung. Meldet sich Claude Code noch nicht bei Deck, zeigt das Panel **Claude Code einbinden**. Ein Klick baut die Hooks in `~/.claude/settings.json` ein. Das AppImage legt seine Programme dafür nach `~/.local/share/amiscara-deck/bin`, weil sich sein eigener Ort bei jedem Start ändert.

Unter Windows nimmt das Entfernen in den Einstellungen Dienst und Hooks mit. Vor dem Entfernen des deb-Pakets oder des AppImage geben Sie `amiscara-deck daemon uninstall` und `amiscara-deck hooks uninstall` ein.

Beim Start öffnet sich das Panel. Es hat keinen Rahmen und steht oben rechts, unter Windows über dem Symbol. Ein Klick daneben oder Esc versteckt es. Ein Klick auf das Symbol (unter Linux im Menü am Symbol "Panel öffnen") öffnet es wieder. Unter Wayland setzt der Desktop das Panel selbst hin, Deck darf es dort nicht platzieren.

Für die Automatik meldet die Oberfläche dem Dienst, wo Sie sind: das vordere Programm, wie lange Sie nichts getippt haben und ob der Bildschirm gesperrt ist. Sitzen Sie am Terminal des Agenten, schweigt Deck wie auf dem Mac. Unter Windows klappt das mit jedem Terminal. Unter Linux kennt Deck das vordere Programm mit X11, mit KDE und mit Hyprland. GNOME mit Wayland verrät es nicht. Dort meldet Deck in der Automatik jede Freigabe, lieber einmal zu oft. Agenten in WSL erkennt Deck nicht am Terminal, auch für sie kommt in der Automatik immer eine Mitteilung.

Selbst bauen (Node.js und Rust, unter Linux zusätzlich WebKitGTK, libdbus und libxcb-randr):

```sh
cd apps/deck-desktop
npm ci
npx tauri build
```

## Befehlszeile

Die App bringt das Programm `amiscara-deck` mit:

```sh
/Applications/AmiscaraDeck.app/Contents/Helpers/amiscara-deck list
```

| Befehl | Aufgabe |
|---|---|
| `list` | alle Agenten einmal ausgeben, `--json` für Skripte |
| `watch` | Änderungen laufend ausgeben |
| `answer <Anfrage> allow\|deny` | eine Anfrage beantworten |
| `hooks status\|install\|uninstall` | Einträge in Claude Code verwalten |
| `daemon status\|install\|uninstall` | den Dienst beim Anmelden starten, ohne die App (macOS: LaunchAgent, Linux: systemd, Windows: Run-Schlüssel) |
| `sim demo` | erfundene Agenten abspielen, zum Ausprobieren ohne Tokens |

`amiscara-deck help` zeigt alle Optionen. Die Ausgabe ist deutsch oder englisch, je nach Umgebung: Es zählt der erste gesetzte Wert aus `DECK_LANGUAGE`, `LC_ALL`, `LC_MESSAGES` und `LANG`.

## Updates

Eine fertige Version prüft beim Start und einmal am Tag, ob es eine neue gibt. Sie lädt sie im Hintergrund und setzt sie beim Beenden ein. Weil eine Menüleisten-App selten beendet wird, meldet das Panel eine wartende Version mit "Jetzt neu starten".

<p align="center">
  <img src="docs/images/update.png" width="420" alt="Das Panel mit dem Hinweis, dass eine neue Version bereit ist">
</p>

Updates sind signiert. In den Einstellungen schalten Sie die automatische Suche ab oder suchen von Hand. Selbst gebaute Debug-Versionen aktualisieren sich nicht.

## Sicherheit und Datenschutz

- Jeder Fehler im Hook-Programm endet still mit Code 0. Dann erscheint der normale Dialog. Deck darf nie der Grund sein, dass ein Agent hängt.
- Ohne verbundene Oberfläche hält Deck keine Anfrage.
- Eine gekürzte Anfrage lässt sich erst erlauben, nachdem der ganze Text gezeigt wurde. Die App und der Dienst prüfen das beide.
- Der Dienst öffnet keinen Netzwerk-Port. Er spricht über einen Unix-Socket, den nur Ihr Benutzer lesen kann.
- Verlauf und Entscheidungslog bleiben auf Ihrem Rechner. Sie wählen 1, 7 oder 30 Tage oder löschen sie sofort. Es gibt keine Telemetrie.
- Ins Netz geht die App nur, um nach Updates zu suchen (abschaltbar) und um Rechner zu erreichen, die Sie selbst eintragen.

Alle Daten liegen in `~/Library/Application Support/Amiscara Deck`.

## Wenn etwas nicht geht

| Problem | Das hilft |
|---|---|
| Ein Agent erscheint nicht | Sind die Hooks eingebaut? Eine laufende Sitzung erscheint erst beim nächsten Ereignis. |
| Keine Mitteilung | Mitteilungen in den Systemeinstellungen erlauben. Schalter prüfen: In "Automatik" schweigt Deck, solange Sie am Terminal sitzen. Fokus-Filter prüfen. |
| Nach dem Verschieben der App passiert nichts | In den Einstellungen "Neu einbauen", damit der neue Pfad eingetragen wird. |
| Der Hintergrunddienst hängt | Mit `pkill -x amiscara-deckd` beenden. Die App startet ihn neu. |
| Die Kontextfüllung stimmt nicht | Größe des Modells in `context-windows.json` eintragen. |

## Entfernen

Bauen Sie zuerst die Einträge aus und löschen Sie danach die App. So bleibt in Claude Code kein Eintrag ohne Programm zurück.

1. In den Einstellungen bei Claude Code und bei Codex "Ausbauen".
2. "Beim Anmelden starten" ausschalten.
3. Die App beenden.
4. Den Dienst beenden: `pkill -x amiscara-deckd`
5. Die App und den Ordner `~/Library/Application Support/Amiscara Deck` löschen.

Die Sicherungen neben `settings.json` bleiben liegen, bis Sie sie löschen.

## Entwickeln

### Selbst bauen

Sie brauchen Xcode, Rust (stable) und [xcodegen](https://github.com/yonaskolb/XcodeGen).

Einmal einrichten:

```sh
./setup.sh
```

Dann die App bauen:

```sh
xcodebuild -project apps/AmiscaraDeck/AmiscaraDeck.xcodeproj -scheme AmiscaraDeck -configuration Release -derivedDataPath target/xcode-release build
```

Ein eigenes Entwicklerzertifikat tragen Sie in `apps/AmiscaraDeck/project.yml` unter `DEVELOPMENT_TEAM` ein. Ohne Zertifikat baut `CODE_SIGNING_ALLOWED=NO` die App.

### Aufbau

| Teil | Aufgabe |
|---|---|
| `amiscara-deckd` | Hintergrunddienst, hält den Zustand und die offenen Anfragen |
| `deck-hook` | kleines Programm, das Claude Code und Codex aufrufen |
| `amiscara-deck` | Befehlszeile |
| Mac-App | SwiftUI, spricht über UniFFI mit dem Rust-Kern |

Die Logik liegt in Rust unter `crates/`. Befunde aus den Prüfungen am echten Programm stehen in `docs/`, die Handtest-Liste in [docs/handtest.md](docs/handtest.md), der Ablauf für Versionen in [docs/release.md](docs/release.md).

### Bilder neu erzeugen

Die Bilder dieser Seite zeichnet die App selbst, mit erfundenen Daten. Die englischen landen in `docs/images/en`:

```sh
TEST_RUNNER_DECK_SCREENSHOT_DIR="$PWD/docs/images" xcodebuild -project apps/AmiscaraDeck/AmiscaraDeck.xcodeproj -scheme AmiscaraDeck -derivedDataPath target/xcode CODE_SIGNING_ALLOWED=NO test -only-testing:AmiscaraDeckTests/ScreenshotTests
```

### Texte übersetzen

Texte im Code sind englisch und markiert: `L10n.t("…")` in Swift, `t("…")` in Rust, Platzhalter als `{name}`. Die Vorlage `po/deck.pot` entsteht aus dem Code, Deutsch steht in `po/de.po`. Nach einer Änderung an einem Text:

```sh
python3 scripts/i18n.py extract
python3 scripts/i18n.py check
```

`check` schlägt fehl, wenn die Vorlage nicht zum Code passt oder ein Text in `de.po` fehlt, leer, unsicher (`fuzzy`) ist oder andere Platzhalter hat. Der Bau macht daraus `Localizable.strings` für die Mac-App.

### Mitarbeiten

Ein Issue je Aufgabe, Branch `feature/<n>-slug` oder `fix/<n>-slug`, Squash-Merge, Eintrag im `CHANGELOG.md` und auf Englisch in `CHANGELOG.en.md`. Vor dem Push:

```sh
cargo fmt --all --check && cargo clippy --workspace --all-targets --locked -- -D warnings && cargo test --workspace --locked
python3 scripts/release-notes.py check
```

Verwandt mit [Amiscara Agents](https://github.com/staude/amiscara-agents), aber unabhängig davon.

## Lizenz

[MIT](LICENSE-MIT) oder [Apache 2.0](LICENSE-APACHE), nach Ihrer Wahl.
