// A note about nothing on the page stands on a wide page at the foot of the strip's room, where that holds it whole, and a caption goes above
// it (SC53, SC64). The person's box about a tap takes its height from the strip.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import { captions } from "../../../src/reset/sound/caption";
import { FakeEvent, fakeDocument } from "../../fake-dom";
import { over } from "../../../src/reset/talk/place";
import { noteBox, page, payload, pressed, set, upNote, wait, type Page } from "../page";

type Shown = Wire["Shown"];
const quiet = payload<Shown>("quiet");
const loose: Wire["Note"] = { line: "a", text: "About nothing here.", beside: { to: "part", id: "mix" }, links: [], leads: null };
let clock = 0;

async function open(shape: string): Promise<Page> {
  const view = { ...structuredClone(quiet.view), notes: [loose], questions: [], days: [], top_line: { line: "x1", voice: "telling" as const, person: null, name: null, face: null, text: "A line.", links: [], leads: null, struck: false, tap: null } };
  return page(["quiet"], (s) => {
    s.open = () => Promise.resolve({ ...structuredClone(quiet), view });
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === shape, addEventListener: () => undefined }) });
  }, () => (clock += 10_000));
}
/** The strip from 500 to 790, its last line ending at `said`, and the loose note's own place high in the panel. */
async function laid(shape: string, said: number): Promise<Page> {
  const p = await open(shape);
  Object.assign(document.documentElement, { clientWidth: 1280 });
  Object.assign(window, { innerHeight: 800 });
  if (shape === RAIL) set(p, ".game > .panel", 800, 0, 480, 800);
  set(p, ".home-notes", 850, 100, 300, 0);
  set(p, ".strip", 200, 500, 500, 290);
  set(p, ".strip > .lines", 228, 509, 444, 270);
  set(p, ".strip > .lines > *", 228, said - 20, 444, 20);
  await pressed();
  assert.equal(upNote(), "a");
  return p;
}
const at = (): number[] => [parseFloat(noteBox().style["left"]!), parseFloat(noteBox().style["top"]!)];

await laid(RAIL, 600);
assert.deepEqual(at(), [228, 790 - 8 - 60], "at the foot of the strip's room");

await laid(RAIL, 740);
assert.equal(at()[1], 110, "no room under the last line: where it stood before");

await laid(UPRIGHT, 600);
assert.equal(at()[1], 110, "one column is as it was");

// nor over the step for a stopped mix (SC43), at the strip's foot or wherever else it stands: the note takes another place
for (const [shape, step] of [[RAIL, [228, 720, 444, 60]], [UPRIGHT, [800, 110, 400, 60]]] as const) {
  const p = await laid(shape, 600);
  set(p, ".stop-lesson", step[0], step[1], step[2], step[3]);
  fakeDocument.body.dispatchEvent(new FakeEvent("click"));
  await wait(20);
  const [left, top] = at(), box = { left: left!, top: top!, width: noteBox().offsetWidth, height: noteBox().offsetHeight };
  assert.ok(noteBox().hidden || !over(box, { left: step[0], top: step[1], width: step[2], height: step[3] }), `the note lies on the stop step at ${shape}: ${JSON.stringify(box)}`);
}

await laid(RAIL, 600);
noteBox().rect = { left: 228, top: 600, width: 320, height: 60, right: 548, bottom: 660 };   // with room under it for the caption
Object.assign(document.documentElement, { clientHeight: 790 });
Object.assign(globalThis, { addEventListener: () => undefined });
const c = captions();
document.body.append(c.node);
Object.assign(c.node, { rect: { left: 300, top: 0, width: 300, height: 30, right: 600, bottom: 30 } });
c.show("a stick breaks");
assert.ok(parseFloat(c.node.style["top"]!) + 30 <= 600, `the caption lies on the note: ${c.node.style["top"]}`);

assert.ok(/\.scene-box \.who-card \{ position: absolute; top: 100%;/.test(readFileSync("src/reset/css/frame.css", "utf8")), "the box about a tapped person takes no height from the picture");
assert.ok(/:has\(\.scene-box \.who-card:not\(\[hidden\]\)\) > \.stage \{ overflow: visible; \}/.test(readFileSync("src/reset/css/frame.css", "utf8")), "nor is it cut off, which a tap would scroll into sight");
