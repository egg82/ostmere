// On a wide page a part that opens above what is read makes the panel's screen longer, and never the window.
import assert from "node:assert/strict";
import { lengthen } from "../../../src/reset/frame/scroll";
import { FakeEl, fakeDocument, install } from "../../fake-dom";

install();
const game = new FakeEl("div"), panel = new FakeEl("div"), screen = new FakeEl("main");
game.className = "game";
panel.className = "panel";
game.append(panel);
panel.append(screen);
fakeDocument.body.append(game);
const box = (top: number, height: number): FakeEl["rect"] => ({ left: 0, right: 10, width: 10, top, bottom: top + height, height });
panel.rect = box(0, 900);
screen.rect = box(100, 500);
Object.assign(document, { documentElement: { scrollHeight: 900 } });
Object.assign(globalThis, { getComputedStyle: () => ({ paddingBottom: "20px" }) });
for (const [wide, body, own] of [[true, undefined, "860px"], [false, "980px", undefined]] as const) {
  Object.assign(window, { matchMedia: () => ({ matches: wide }) });
  screen.style["minHeight"] = fakeDocument.body.style["minHeight"] = undefined as never;
  lengthen(screen as unknown as HTMLElement, 80);
  assert.deepEqual([fakeDocument.body.style["minHeight"], screen.style["minHeight"]], [body, own]);
}
