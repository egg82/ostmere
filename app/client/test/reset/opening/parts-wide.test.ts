// On a wide page a part that opens above what is read makes the panel's screen longer, and never the window.
import assert from "node:assert/strict";
import { lengthen } from "../../../src/reset/frame/scroll";
import { install } from "../../fake-dom";

install();
const game = document.createElement("div"), panel = document.createElement("div"), screen = document.createElement("main");
game.className = "game";
panel.className = "panel";
game.append(panel);
panel.append(screen);
document.body.append(game);
const box = (top: number, height: number) => ({ rect: { left: 0, right: 10, width: 10, top, bottom: top + height, height } });
Object.assign(panel, box(0, 900));
Object.assign(screen, box(100, 500));
Object.assign(document, { documentElement: { scrollHeight: 900 } });
Object.assign(globalThis, { getComputedStyle: () => ({ paddingBottom: "20px" }) });
for (const [wide, body, own] of [[true, "", "860px"], [false, "980px", ""]] as const) {
  Object.assign(window, { matchMedia: () => ({ matches: wide }) });
  screen.style.minHeight = document.body.style.minHeight = "";
  lengthen(screen, 80);
  assert.deepEqual([document.body.style.minHeight, screen.style.minHeight], [body, own]);
}
