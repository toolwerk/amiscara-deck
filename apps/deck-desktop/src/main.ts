import { mount } from "svelte";
import { getCurrentWindow } from "@tauri-apps/api/window";
import App from "./App.svelte";
import MainWindow from "./MainWindow.svelte";
import Settings from "./Settings.svelte";
import { loadTexts } from "./i18n";
import { followTextSize, load } from "./textSize.svelte";
import "./theme.css";
import "./style.css";

await loadTexts();
// The text size before the first picture, so it never shows in the wrong one.
load();
followTextSize();
const target = document.getElementById("app");
// One page for all windows: the label of the window picks what it shows.
const pages = { main: MainWindow, settings: Settings };
const label = getCurrentWindow().label;
if (target) mount(label === "main" || label === "settings" ? pages[label] : App, { target });
