// A scene by single taps, by "Show the rest", and what it reports (SC5 to SC15).
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { fakeDocument, type FakeEl } from "../fake-dom";
import { changed, page, payload, wait } from "./page";

const long = payload<Wire["Shown"]>("scene_45_lines").view.scene!;
const shown = (kind: string, id: string): unknown => ({ kind, scene_id: id });

// by taps anywhere: one line at a tap, none by itself, and the line that waits only by its thing
let p = await page(["scene_45_lines"]);
const box = (): FakeEl => p.root.querySelector(".saying")!;
assert.equal(p.lines().length, 1);
await wait(150);
assert.equal(p.lines().length, 1, "a line went by itself");
for (let i = 2; i <= 6; i++) { box().click(); assert.equal(p.lines().length, i); }
assert.equal(p.main().textContent, "The open tin");
assert.equal(p.root.querySelector(".tap-mark")!.hidden, false, "the thing is marked in the picture");
box().click();
assert.equal(p.lines().length, 6, "a tap beside the thing went on");
p.root.querySelector(".tap-mark")!.click();
assert.equal(p.lines().length, 7);
assert.equal(p.root.querySelector(".tap-mark")!.hidden, true);
const struck = p.lines()[6]!;
assert.equal(struck.querySelector("s")!.textContent, "Paint it blue.");
assert.equal(struck.querySelector(".words > .heard-only")!.textContent, "crossed out: Paint it blue.");
while (p.lines().length < 44) box().click();
assert.equal(p.server.asked.length, 0, "reported before its last line");
assert.deepEqual([8, 9].map((i) => p.lines()[i]!.querySelector(".name")!.textContent), ["The man with the ladder", "Pim Attercliffe"]);
box().click();
await wait();
assert.deepEqual(p.server.asked, [{ after: 312, action: shown("scene_shown", long.scene_id) }]);
assert.deepEqual(p.root.querySelectorAll(".moved > li > .heard-only").map((n) => n.textContent), ["Into the stores: 12 buttons", "Out of the stores: 4 red paint"]);
assert.equal(p.main().textContent, "Close");
assert.equal(p.lines().length, 45, "the next view waits for the player");
p.main().click();
await wait();
assert.ok(p.root.querySelector(".home-screen"));

// "Show the rest": as far as each thing to tap in turn, then to the end; one press for each on the keyboard's button
p = await page(["scene_taps", "scene_day", "close_end"]);
const node = p.main();
const stops: [string, number][] = [];
while (p.main().textContent !== "Close") {
  if (!p.rest().disabled) { p.rest().focus(); p.rest().click(); }
  assert.equal(fakeDocument.activeElement, p.main(), "the keyboard was left on a button that is gone");
  if (p.main().textContent !== "Close") { stops.push([p.main().textContent, p.lines().length]); p.main().click(); }
}
assert.deepEqual(stops, [["The open tin", 2], ["The brush on the wall", 3], ["The painted door", 7], ["The ladder", 8]]);
assert.equal(p.main(), node, "the main button is one button all through");
assert.equal(new Set(p.lines().map((n) => n.classList.contains("journal") ? "journal" : n.classList.contains("person") ? "person" : "telling")).size, 3);
await wait();
p.main().click();
await wait(80);
assert.equal(p.lines().length, 10, "the close goes straight to its next scene, under the one before");
p.main().click();
await wait();
assert.ok(p.root.querySelector(".end-screen"), "and ends on its own screen");
assert.deepEqual(p.server.asked.map((a) => a.after), [312, 313]);
p.main().click();
assert.ok(p.root.querySelector(".home-screen"));

// an end that no answer came to is reported again before the page leaves it
let cut = true;
p = await page(["scene_day"], (server) => {
  const act = server.act;
  server.act = (r) => (cut ? Promise.reject(new Error("cut off")) : act(r));
});
p.main().click();
await wait();
assert.equal(p.lines().length, 1, "left a scene the server never heard the end of");
cut = false;
p.main().click();
await wait();
assert.equal(p.server.asked.length, 1);
assert.ok(p.root.querySelector(".home-screen"));

// the end screen of the last open stretch: its title over its lines, and going on is reported (EN159)
p = await page(["edge_end"]);
const { edge, title } = payload<Wire["Shown"]>("edge_end").view.end!;
assert.equal(p.root.querySelector(".end-words > h1")!.textContent, title);
p.main().click();
await wait();
assert.deepEqual(p.server.looked, [edge]);
assert.ok(p.root.querySelector(".home-screen"));

// a gift that found its store full, or came to less than one, says nothing (never "0 buttons")
const gift = long.moved.find((a) => a.units > 0)!;
assert.ok(gift);
p = await page(["scene_45_lines"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), (v) =>
  ({ ...v, scene: { ...v.scene!, lines: v.scene!.lines.slice(0, 1), moved: [{ ...gift, units: 0 }, { ...gift, units: 1 }, gift] } })); });
await wait();
assert.deepEqual(p.root.querySelectorAll(".moved > li > .heard-only").map((n) => n.textContent), ["Into the stores: 12 buttons"]);
