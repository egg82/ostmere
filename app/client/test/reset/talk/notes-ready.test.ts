// A note that finds no clear gap covers a tile that can't be tapped now before one that can (SC53): a full phone's page, the note beside
// the bar at its foot, and right over that bar the one job that can be tapped.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { over, type Box } from "../../../src/reset/talk/place";
import { FakeEvent, fakeDocument } from "../../fake-dom";
import { noteBox, page, payload, pressed, upNote, wait } from "../page";

const quiet = payload<Wire["Shown"]>("quiet");
const view: Wire["View"] = { ...quiet.view, questions: [], notes: [{ line: "a", text: "About a.", beside: { to: "part", id: "mix" }, links: [], leads: null }] };
let clock = 0;
const p = await page(["quiet"], (s) => { s.open = () => Promise.resolve({ ...quiet, view }); }, () => (clock += 10_000));

const set = (node: { rect: unknown }, b: Box): void => { node.rect = { ...b, right: b.left + b.width, bottom: b.top + b.height }; };
const tiles = p.root.querySelectorAll(".work-card").slice(0, 3), taps = tiles.map((t) => t.querySelector(":scope > .card-tap")!);
tiles.forEach((tile, i) => {
  for (const name of ["ready", "unready", "running"]) tile.classList.remove(name);
  tile.classList.add(i === 2 ? "ready" : "unready");
});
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
