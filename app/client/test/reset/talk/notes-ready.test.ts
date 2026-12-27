// A note never lies on a button that can be pressed, nor on a tile that takes a tap (SC53): one that can't start may be covered. A full
// phone's page, the note beside the bar at its foot, and right over that bar the one job that can be tapped.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { over, type Box } from "../../../src/reset/talk/place";
import { FakeEvent, fakeDocument } from "../../fake-dom";
import { noteBox, page, payload, pressed, upNote, wait } from "../page";

const quiet = payload<Wire["Shown"]>("quiet");
/** Every card takes a press of "Add to Next". */
const view: Wire["View"] = { ...quiet.view, cards: quiet.view.cards.map((c) => ({ ...c, may_queue: true })), questions: [], notes: [{ line: "a", text: "About a.", beside: { to: "part", id: "mix" }, links: [], leads: null }] };
let clock = 0;
const p = await page(["quiet"], (s) => { s.open = () => Promise.resolve({ ...quiet, view }); }, () => (clock += 10_000));

const set = (node: { rect: unknown }, b: Box): void => { node.rect = { ...b, right: b.left + b.width, bottom: b.top + b.height }; };
const tiles = p.root.querySelectorAll(".work-card").slice(0, 3), taps = tiles.map((t) => t.querySelector(":scope > .card-tap")!);
const mark = (...third: string[]): void => tiles.forEach((tile, i) => {
  for (const name of ["ready", "unready", "running"]) tile.classList.remove(name);
  tile.classList.add(...(i === 2 ? third : ["unready"]));
});
mark("ready");
taps.forEach((tap, i) => set(tap, { left: 8, top: 397 + i * 57, width: 296, height: 49 }));
set(p.root.querySelector(".th")!, { left: 0, top: 630, width: 238, height: 52 });
await pressed();
set(noteBox(), { left: 0, top: 0, width: 240, height: 93 });
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(5);
assert.equal(upNote(), "a");
assert.equal(tiles.length, 3, "three tiles stand on it");

const at = (side: string): number => parseFloat(noteBox().style[side as "left"]!);
const box: Box = { left: at("left"), top: at("top"), width: 240, height: 93 };
assert.ok(!over(box, { left: 8, top: 511, width: 296, height: 49 }), `the note lies on the tile that can be tapped: ${JSON.stringify(box)}`);
assert.ok(box.top + box.height <= 630, "and over its thing");

// a tile whose tap starts a round can be tapped while the mix works it too, which fills it: the note of the mix, and the rule's by
// its tab. One that the player's own tap runs can't, and the note may lie on it.
const under = (top: number): Box => ({ left: 8, top, width: 296, height: 49 });
set(p.root.querySelector('.tab[data-tab="rules"]')!, { left: 119, top: 682, width: 72, height: 56 });
const beside = async (line: string, part: string, job: string | null): Promise<Box> => {
  p.held.take({ kind: "view", view: { ...view, actions: (view.actions += 1), notes: [{ ...view.notes[0]!, line, beside: { to: "part", id: part } }],
    days: view.days.map((d, i) => (i === 0 ? { ...d, job } : d)) } });
  mark("ready", "running");   // the view has drawn the tiles afresh
  fakeDocument.body.dispatchEvent(new FakeEvent("click"));
  await wait(20);
  assert.equal(upNote(), line);
  return { left: at("left"), top: at("top"), width: 240, height: 93 };
};
for (const [line, part] of [["b", "mix"], ["r", "rules"]] as const) {
  const stood = await beside(line, part, null);
  assert.ok(!over(stood, under(511)), `the note of ${part} lies on a tile that the mix works: ${JSON.stringify(stood)}`);
}
assert.ok(!over(await beside("c", "mix", tiles[2]!.querySelector(":scope > .card-tap")!.dataset["card"]!), under(511)), "a tile in the player's hands takes one more, and holds it off too");

// a tile under a flat face: its button "Add to Next" holds the note off, and so does a tile that waits for the hands, which adds one
const way = tiles[2]!.querySelector(":scope > .card-queue")!;
assert.equal(way.hidden, false);
set(way, under(440));
mark("unready");
assert.ok(!over(await beside("y", "mix", null), under(440)), "the note lies on Add to Next");
set(way, under(0));
mark("busy");
assert.ok(!over(await beside("z", "mix", null), under(511)), "the note lies on a tile whose tap goes into Next");

// every place by its thing lies on a job that can be tapped (a phone's page full of them): the note waits, and comes once one doesn't
[[0, 620], [690, 4000]].forEach(([top, height], i) => set(taps[i]!, { left: 0, top: top!, width: 4000, height: height! }));
mark("ready");
tiles.forEach((tile) => { tile.classList.remove("unready"); tile.classList.add("ready"); });
p.held.take({ kind: "view", view: { ...view, actions: (view.actions += 1), notes: [{ ...view.notes[0]!, line: "w" }] } });
await wait(20);
tiles.forEach((tile) => { tile.classList.remove("unready"); tile.classList.add("ready"); });
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(20);
assert.equal(noteBox().hidden, true, `the note lies on a job that can be tapped, at ${noteBox().style.top}`);
mark("unready");
tiles.forEach((tile) => { tile.classList.remove("ready"); tile.classList.add("unready"); });
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(20);
assert.equal(upNote(), "w");
