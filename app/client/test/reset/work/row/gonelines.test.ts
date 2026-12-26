// The line of a job that has just ended has the card's tile, dimmed, with nothing to press, and goes as a card that is over does
// (SC22): no finger down and 1.5 seconds after the last press, or 8 at most. It stands that long at the least.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../../src/api/reset";
import { FakeEvent } from "../../../fake-dom";
import { page, payload, changed, type Page } from "../../page";
import { at, send } from "../tiles";

const end = (card: string, when: number): Wire["Ended"] =>
  ({ card, name: `the ${card}`, result: null, lines: [], hurts: [{ person: "p", name: "Nan", bed_until: 9e9, work_until: 9e9 }], left_undone: false, replaced: false, at: when, unheard: false });
const view = at([{ group: "could_start" }], { ended: [end("a", 5), end("b", 6), end("c", 7)] });

let ms = 0;
const timers: { f: () => void; ms: number }[] = [];
const up = async (): Promise<Page> => {
  timers.length = 0;
  const p = await page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => view); }, () => ms);
  Object.assign(window, { setTimeout: (f: () => void, after: number) => timers.push({ f, ms: after }), clearTimeout: () => undefined });
  send(p, view);   // drawn again with this window's timers
  return p;
};
const pass = (by: number): void => { ms += by; for (const t of timers.splice(0)) if (t.ms <= 1500) t.f(); else timers.push(t); };
const lines = (p: Page): number => p.root.querySelectorAll(".work-page .gone-card").length;
const tap = (p: Page): void => { for (const type of ["pointerdown", "pointerup"]) p.root.querySelector(".tab")!.dispatchEvent(new FakeEvent(type)); };

// the tile, and nothing on it to press
let p = await up();
assert.equal(lines(p), 3);
for (const row of p.root.querySelectorAll(".gone-card")) {
  assert.ok(row.classList.contains("unready"), "dimmed");
  assert.equal(row.querySelector(".card-tap")?.tagName.toLowerCase(), "div", "the tile, and it is no button");
  assert.equal(row.querySelectorAll("button").length, 0, "no menu and no When ready");
}
const css = readFileSync("src/reset/css/party.css", "utf8");
assert.ok(/^\.gone-card \.hurt-until::before \{ background: currentcolor; \}$/m.test(css), "nothing in red");
assert.ok(/^\.work-card\.gone-card > div\.card-tap \{[^}]*cursor: default;/m.test(css), "nothing says it can be pressed");

// untouched, they stand a second and a half
pass(1499);
assert.equal(lines(p), 3);
pass(1);
assert.equal(lines(p), 0, "they go");
send(p, { ...view });
assert.equal(lines(p), 0, "and don't come back with the next view");

// nor when the page is come back to
p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === "town")!.click();
p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === "work")!.click();
assert.equal(lines(p), 0, "one that has gone stays gone");

// 1.5 seconds after the last press
p = await up();
pass(1000);
tap(p);
pass(50);
pass(1400);
assert.equal(lines(p), 3, "a press holds them");
pass(100);
assert.equal(lines(p), 0);

// 8 seconds at most, however the page is tapped
p = await up();
for (let n = 0; n < 19; n++) { pass(400); tap(p); }
assert.equal(lines(p), 3, "tapped every 0.4 s, they wait");
pass(400);
assert.equal(lines(p), 0, "8 seconds is the longest");

// but never from under a finger
p = await up();
p.root.querySelector(".tab")!.dispatchEvent(new FakeEvent("pointerdown"));
pass(9000);
assert.equal(lines(p), 3);
p.root.querySelector(".tab")!.dispatchEvent(new FakeEvent("pointerup"));
pass(50);
assert.equal(lines(p), 0);
