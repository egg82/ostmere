// A note stands beside its thing and goes when that thing is used, said to the server as the cross says it (SC53). What the server
// sends beside what is tests/game/shown/told's to show.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type To = NonNullable<Wire["Note"]["beside"]>["to"];
const quiet = payload<Wire["Shown"]>("quiet");
const COMING = { at: quiet.view.at + 3600, later: false };
const note = (line: string, to: To, id: string): Wire["Note"] => ({ line, text: `About ${id}.`, beside: { to, id }, links: [] });
const NOTES = [note("mix", "part", "mix"), note("rules", "part", "rules"), note("coming", "part", "coming"),
  note("skill", "skill", "k1"), note("store", "store", "s00")];

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const button = (p: Page, says: string): FakeEl => all(p, "button").find((b) => b.textContent === says)!;
const lines = (p: Page, sel: string): (string | undefined)[] => all(p, `${sel} .note`).map((n) => n.dataset["note"]);
const up = (p: Page, line: string): number => all(p, `[data-note="${line}"]`).length;

async function open(change: (v: View) => View, clock?: () => number): Promise<{ p: Page; view: View }> {
  const view = change({ ...structuredClone(quiet.view), coming: COMING, notes: structuredClone(NOTES) });
  const p = await page(["quiet"], (server) => {
    server.open = () => Promise.resolve({ ...structuredClone(quiet), view });
    server.act = () => server.open();   // what is done doesn't dismiss: the next view still has the notes
  }, clock);
  return { p, view };
}

// each beside its thing
let { p } = await open((v) => v);
assert.deepEqual(lines(p, ".home-notes"), [], "a note whose thing is on a page is at home too");
assert.deepEqual(lines(p, ".day-notes"), ["mix"]);
assert.deepEqual(lines(p, ".coming-notes"), ["coming"]);
press(one(p, '[data-tab="town"]'));
assert.deepEqual(lines(p, '.skill-row[data-skill="k1"]'), ["skill"]);
press(one(p, '[data-tab="work"]'));
press(one(p, ".to-day"));
assert.deepEqual(lines(p, ".rule-notes"), ["rules"]);

// where the thing is on no screen the note is on the home screen: no rule can be made before there is a mix
({ p } = await open((v) => ({ ...v, mixes: [], notes: [NOTES[1]!] })));
assert.deepEqual(lines(p, ".home-notes"), ["rules"]);
({ p } = await open((v) => ({ ...v, days: [], notes: [NOTES[0]!] })));
assert.deepEqual(lines(p, ".home-notes"), ["mix"]);

// a thing used: its note is gone and the server is told, and only its own
const uses: readonly [string, (p: Page) => void | Promise<void>][] = [
  ["rules", (at) => { press(one(at, ".to-day")); press(one(at, ".mix-rules summary")); }],
  ["skill", (at) => { press(one(at, '[data-tab="town"]')); press(one(at, ".skill-row .skill-name")); }],
  ["store", (at) => { press(one(at, '.store-row[data-store="s00"] .store-name')); }],
  ["mix", async (at) => {
    press(one(at, ".to-day"));
    for (let n = 0; n < 2; n++) { if (all(at, ".mix-tile").length === 0) press(button(at, "Add")); press(all(at, ".mix-tile")[0]!); }
    press(button(at, "Save"));
    await wait(20);
  }],
];
for (const [line, use] of uses) {
  ({ p } = await open((v) => (line === "mix" ? { ...v, mixes: [] } : v)));
  assert.ok(!p.server.looked.includes(line), `${line}: dismissed before anything was used`);
  await use(p);
  await wait(20);
  assert.deepEqual(p.server.looked.filter((id) => NOTES.some((n) => n.line === id)), [line]);
  assert.equal(up(p, line), 0, `${line} is still up`);
}

// a tap on a note itself uses nothing
({ p } = await open((v) => v));
press(one(p, '[data-tab="town"]'));
press(one(p, ".skill-row .note-words"));
assert.deepEqual(p.server.looked.filter((id) => id === "skill"), []);

// the card
({ p } = await open((v) => ({ ...v, notes: [note("card", "card", v.cards[0]!.card)] })));
assert.equal(up(p, "card"), 1);
press(one(p, `[data-card="${quiet.view.cards[0]!.card}"]`));
await wait(20);
assert.ok(p.server.looked.includes("card"));
assert.equal(up(p, "card"), 0);

// the countdown's note speaks of a time: with none on the page it is drawn nowhere and stays undismissed, and is back beside the next
for (const opened of [null, { open_parts: ["mix" as const], open_skills: [] }]) {
  const made = await open((v) => ({ ...v, coming: null, opened, notes: [NOTES[2]!] }));
  p = made.p;
  assert.equal(up(p, "coming"), 0, "it is up with no time on the page");
  assert.deepEqual(p.server.looked, []);
  p.held.take({ kind: "view", view: { ...made.view, actions: made.view.actions + 1, coming: COMING } });
  await wait(20);
  assert.deepEqual(lines(p, ".coming-notes"), ["coming"]);
}

// a note that comes while a finger is down waits, so that nothing moves under it
{
  let now = 0;
  const made = await open((v) => ({ ...v, notes: [] }), () => now);
  p = made.p;
  const finger = one(p, '[data-tab="work"]');
  finger.dispatchEvent(new FakeEvent("pointerdown"));
  p.held.take({ kind: "view", view: { ...made.view, actions: made.view.actions + 1, notes: [NOTES[0]!] } });
  assert.equal(up(p, "mix"), 0, "it came under the finger");
  finger.dispatchEvent(new FakeEvent("pointerup"));
  now = 10_000;
  await wait(1600);
  assert.deepEqual(lines(p, ".day-notes"), ["mix"]);
}
