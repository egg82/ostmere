// The line of a job that has just ended has the card's tile, dimmed, with nothing to press. One that ended while Tasks wasn't open
// stands until the page is left. One that ends while the player watches stands 8 seconds at the least, whatever is pressed, and
// then goes with no finger down and 1.5 seconds after the last press (801), or, after 8 seconds more of that wait, at the next
// moment no finger is down (SC22). The same job's new row waits until the line has gone.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../../src/api/reset";
import { FakeEvent, fakeDocument } from "../../../fake-dom";
import { page, payload, changed, type Page } from "../../page";
import { at, send, type Card, type View } from "../tiles";

const end = (card: string, when: number): Wire["Ended"] =>
  ({ card, name: `the ${card}`, result: null, lines: [], hurts: [{ person: "p", name: "Nan", bed_until: 9e9, work_until: 9e9 }], brought: [], left_undone: false, replaced: false, at: when, unheard: false });
const OPENED = payload<Wire["Shown"]>("thirty_cards").view.at;
const other: Partial<Card> = { group: "could_start" };
const quiet = at([other]);
const before = at([other], { ended: [end("a", 5), end("b", 6), end("c", 7)] });
const during = at([other], { ended: [end("a", OPENED + 100), end("b", OPENED + 101), end("c", OPENED + 102)] });

let ms = 0;
const timers: { f: () => void; due: number }[] = [];
const up = async (first: View): Promise<Page> => {
  timers.length = 0;
  const p = await page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => first); }, () => ms);
  Object.assign(window, { setTimeout: (f: () => void, after: number) => timers.push({ f, due: ms + after }), clearTimeout: () => undefined });
  send(p, first);   // drawn again with this window's timers
  return p;
};
const pass = (by: number): void => { ms += by; for (const t of timers.splice(0)) if (t.due <= ms) t.f(); else timers.push(t); };
const watched = async (): Promise<Page> => { const p = await up(quiet); send(p, during); return p; };
const lines = (p: Page): number => p.root.querySelectorAll(".work-page .gone-card").length;
const finger = (p: Page, type: string): void => { p.root.querySelector(".tab")!.dispatchEvent(new FakeEvent(type)); };
const tap = (p: Page): void => { finger(p, "pointerdown"); finger(p, "pointerup"); };
const tab = (p: Page, name: string): void => { p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === name)!.click(); };
const seen = (state: string): void => { Object.assign(document, { visibilityState: state }); fakeDocument.fire(new FakeEvent("visibilitychange"), false); };
const rowOf = (p: Page, card: string): boolean => p.root.querySelectorAll(".work-page .card-more").some((m) => m.dataset["card"] === card);

// the tile, and nothing on it to press
let p = await up(before);
assert.equal(lines(p), 3);
for (const row of p.root.querySelectorAll(".gone-card")) {
  assert.ok(row.classList.contains("unready"), "dimmed");
  assert.equal(row.querySelector(".card-tap")?.tagName.toLowerCase(), "div", "the tile, and it is no button");
  assert.equal(row.querySelectorAll("button").length, 0, "no menu and no When ready");
}
const css = readFileSync("src/reset/css/party.css", "utf8");
assert.ok(/^\.gone-card \.hurt-until::before \{ background: currentcolor; \}$/m.test(css), "nothing in red");
assert.ok(/^\.work-card\.gone-card > div\.card-tap \{[^}]*cursor: default;/m.test(css), "nothing says it can be pressed");

// ended before the page was opened: they stand however long it is looked at, and pressing changes nothing
pass(60_000);
tap(p);
pass(60_000);
send(p, { ...before });
assert.equal(lines(p), 3, "until the page is left");
// put away and come back to is not leaving it
seen("hidden");
seen("visible");
assert.equal(lines(p), 3, "still there on coming back");
// left, they have gone for good
tab(p, "town");
tab(p, "work");
assert.equal(lines(p), 0, "gone once the page is left");

// ended while watched: 8 seconds at the least
p = await watched();
assert.equal(lines(p), 3);
pass(7999);
assert.equal(lines(p), 3);
pass(1);
assert.equal(lines(p), 0, "untouched, they go at 8 seconds");
send(p, { ...during });
assert.equal(lines(p), 0, "and don't come back with the next view");

// however the page is pressed, and then 1.5 seconds after the last press
p = await watched();
for (let n = 0; n < 30; n++) { pass(400); tap(p); }
assert.equal(lines(p), 3, "pressed every 0.4 s past 8 seconds");
pass(1499);
assert.equal(lines(p), 3);
pass(1);
assert.equal(lines(p), 0);

// and one that has waited out SC22's own 8 seconds on top goes with no finger down, though the presses go on
p = await watched();
for (let n = 0; n < 15; n++) { pass(1000); tap(p); }
pass(999);
assert.equal(lines(p), 3, "pressed every second, still there just short of 16 seconds");
pass(1);
assert.equal(lines(p), 0, "and gone at 16");

// and never from under a finger
p = await watched();
finger(p, "pointerdown");
pass(9000);
assert.equal(lines(p), 3);
finger(p, "pointerup");
pass(50);
pass(1500);
assert.equal(lines(p), 0);

// the same job can be started again: its new row waits for the line to have gone
p = await watched();
send(p, at([other, { card: "a", name: "the a", group: "could_start" }], { ended: during.ended }));
assert.equal(lines(p), 3);
assert.ok(!rowOf(p, "a"), "no row while the line stands");
pass(8000);
assert.equal(lines(p), 0);
assert.ok(rowOf(p, "a"), "then its row");

// so too with one that stands until the page is left, over coming back as well
p = await up(before);
send(p, at([other, { card: "a", name: "the a", group: "could_start" }], { ended: before.ended }));
assert.ok(!rowOf(p, "a"));
seen("hidden");
seen("visible");
assert.equal(lines(p), 3);
assert.ok(!rowOf(p, "a"), "nor on coming back");
tab(p, "town");
tab(p, "work");
assert.ok(rowOf(p, "a"), "left and opened again, the row");
assert.equal(lines(p), 0);

// one that ends while watched has its line where its row stood: same group, same place, and no other card moves
const stack = (p: Page): string[] => p.root.querySelectorAll(".work-page .work-card")
  .map((c) => c.querySelector(".card-more")?.dataset["card"] ?? `line ${c.querySelector(".gone-name")!.textContent}`);
const three: Partial<Card>[] = [{ card: "p", group: "could_start" }, { card: "a", name: "the a", group: "could_start" }, { card: "q", group: "could_start" }];
const ran = [end("a", OPENED + 100)];
const without = at([three[0]!, three[2]!], { ended: ran });

p = await up(at(three));
send(p, without);
assert.deepEqual(stack(p), ["p", "line the a", "q"], "where its row stood");
pass(8000);
assert.deepEqual(stack(p), ["p", "q"], "and then it goes");

// one that has waited out both of SC22's bounds goes at once: its old row doesn't come back for a last wait
p = await up(at(three));
send(p, without);
for (let n = 0; n < 16; n++) { pass(1000); tap(p); }
assert.deepEqual(stack(p), ["p", "q"], "gone, and no row in its stead");

// the same job's new row comes where the line stood
p = await up(at(three));
send(p, at(three, { ended: ran }));
p = await up(at(three));
send(p, without);
send(p, at(three, { ended: ran }));
assert.deepEqual(stack(p), ["p", "line the a", "q"]);
pass(8000);
assert.deepEqual(stack(p), ["p", "a", "q"]);

// one that ended while Tasks wasn't open has no place to keep: it stands first of what is new
p = await up(at(three.filter((c) => c.card !== "a"), { ended: [end("a", 5)] }));
assert.deepEqual(stack(p), ["line the a", "p", "q"]);

// and it is as tall as the row was, so that nothing under it moves up
p = await up(at(three));
p.root.querySelectorAll(".work-page .work-card")[1]!.rect.height = 59;
send(p, without);
const tall = (): string | undefined => p.root.querySelector(".work-page .gone-card")!.style["minHeight"];
assert.equal(tall(), "59px");
send(p, { ...without });
assert.equal(tall(), "59px", "drawn again, though its row is off the page");
