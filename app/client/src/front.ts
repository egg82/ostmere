// The front page's entry once the new game is released (bundled to front.js): today's look, leading to the new game.
import "./controls.css";
import "./game.css";
import "./front.css";
import "./reset/css/scene/picture.css";
import "./door/camp.css";
import { httpApi } from "./api/api";
import { takeJoinLink } from "./app/joinlink";
import { browserStraight } from "./app/straight";
import { wireDoor } from "./door/door";
import { follow } from "./prefs/page";
import { initTelemetry } from "./telemetry";
import { walkOffStale } from "./ui/back";

follow();
walkOffStale();
const join = takeJoinLink();   // off the address bar before the analytics load
initTelemetry();
// Back from the game's page restores this one as it was left, with its button pressed.
addEventListener("pageshow", (e) => { if (e.persisted) location.reload(); });
void wireDoor(httpApi, join, { straight: browserStraight(), go: () => { location.assign("/play"); } });
// The page loaded whole: a later failed boot may reload once again (static/index.html, bootFailed).
addEventListener("load", () => {
  if ("ashfallBootFailed" in window) return;
  try { sessionStorage.removeItem("ashfall.boot.reloaded"); } catch { /* no storage: no mark either */ }
});
