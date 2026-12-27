// A note stands beside its thing and goes when that thing is used, said to the server as the cross says it (SC53). What the server
// sends beside what is tests/game/shown/told's to show.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { noteBox, openStores, page, payload, pressed, set, upNote, wait, type Page } from "../page";

type View = Wire["View"];
type To = NonNullable<Wire["Note"]["beside"]>["to"];
const quiet = payload<Wire["Shown"]>("quiet");
const COMING = { at: quiet.view.at + 3600, later: false };
const note = (line: string, to: To, id: string): Wire["Note"] => ({ line, text: `About ${id}.`, beside: { to, id }, links: [], leads: null });
const NOTES = [note("mix", "part", "mix"), note("rules", "part", "rules"), note("coming", "part", "coming"),
  note("skill", "skill", "k1"), note("store", "store", "s00")];

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const button = (p: Page, says: string): FakeEl => all(p, "button").find((b) => b.textContent === says)!;

async function open(change: (v: View) => View, clock?: () => number): Promise<{ p: Page; view: View }> {
  const view = change({ ...structuredClone(quiet.view), coming: COMING, notes: structuredClone(NOTES) });
  const p = await page(["quiet"], (server) => {
    server.open = () => Promise.resolve({ ...structuredClone(quiet), view });
    server.act = () => server.open();   // what is done doesn't dismiss: the next view still has the notes
  }, clock);
  return { p, view };
}

// each beside its thing, which alone is in sight
const noted = (p: Page): string[] => all(p, ".noted").map((n) => n.className);
let { p } = await open((v) => v);
const beside = async (line: string, thing: string): Promise<void> => {
  for (const n of p.root.querySelectorAll("*")) n.rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
  set(p, thing);
  await pressed();
  assert.equal(upNote(), line, `no ${line} beside ${thing}`);
  assert.deepEqual(all(p, ".noted"), thing === ".home-notes" ? [] : [one(p, thing)], `${thing} has the wrong ring: ${noted(p)}`);
};
await beside("mix", ".th");
await beside("coming", ".coming-line");
press(one(p, '[data-tab="town"]'));
await beside("skill", '.skill-row[data-skill="k1"]');
press(one(p, '[data-tab="work"]'));
await beside("rules", '.tab[data-tab="rules"]');

// where the thing is on no screen the note is on the home screen: there is no rules tab before its record
({ p } = await open((v) => ({ ...v, screens: v.screens.filter((s) => s.screen !== "rules"), notes: [NOTES[1]!] })));
await beside("rules", ".home-notes");
({ p } = await open((v) => ({ ...v, days: [], notes: [NOTES[0]!] })));
await beside("mix", ".home-notes");

// a thing used: its note is gone and the server is told, and only its own
const uses: readonly [string, (p: Page) => void | Promise<void>][] = [
  ["rules", (at) => { press(one(at, '.tab[data-tab="rules"]')); }],
  ["skill", (at) => { press(one(at, '[data-tab="town"]')); press(one(at, ".skill-row .skill-name")); }],
  ["store", (at) => { openStores(at.root); press(one(at, '.store-row[data-store="s00"] .store-name')); }],
  ["mix", async (at) => {
    press(one(at, ".th-edit"));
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
  set(p, "*");
  await pressed();
  assert.ok(upNote() !== line, `${line} is still up`);
}

// a tap on a note itself uses nothing
({ p } = await open((v) => ({ ...v, notes: [NOTES[3]!] })));
press(one(p, '[data-tab="town"]'));
await beside("skill", '.skill-row[data-skill="k1"]');
press(noteBox().querySelector(".note-words")!);
assert.deepEqual(p.server.looked.filter((id) => id === "skill"), []);

// the card
({ p } = await open((v) => ({ ...v, notes: [note("card", "card", v.cards[0]!.card)] })));
await beside("card", `[data-card="${quiet.view.cards[0]!.card}"]`);
press(one(p, `[data-card="${quiet.view.cards[0]!.card}"]`));
await wait(20);
assert.ok(p.server.looked.includes("card"));
await pressed();
assert.equal(upNote(), null);

// the countdown's note speaks of a time: with none on the page it is drawn nowhere and stays undismissed, and is back beside the next
for (const opened of [null, { open_parts: ["mix" as const], open_skills: [] }]) {
  const made = await open((v) => ({ ...v, coming: null, opened, notes: [NOTES[2]!] }));
  p = made.p;
  set(p, "*");
  await pressed();
  assert.equal(upNote(), null, "it is up with no time on the page");
  assert.deepEqual(p.server.looked, []);
  p.held.take({ kind: "view", view: { ...made.view, actions: made.view.actions + 1, coming: COMING } });
  await wait(20);
  await beside("coming", ".coming-line");
}

// a note that comes while a finger is down waits, so that nothing moves under it
{
  let now = 0;
  const made = await open((v) => ({ ...v, notes: [] }), () => now);
  p = made.p;
  set(p, "*");
  noteBox().rect = { left: 0, top: 0, width: 240, height: 60, right: 240, bottom: 60 };
  const finger = one(p, '[data-tab="work"]');
  finger.dispatchEvent(new FakeEvent("pointerdown"));
  p.held.take({ kind: "view", view: { ...made.view, actions: made.view.actions + 1, notes: [NOTES[0]!] } });
  set(p, ".to-day");
  assert.equal(upNote(), null, "it came under the finger");
  finger.dispatchEvent(new FakeEvent("pointerup"));
  now = 1400;
  fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
  await wait(200);
  assert.equal(upNote(), null, "it came within a second and a half of the press");
  now = 10_000;
  await wait(1600);
  assert.equal(upNote(), "mix");
}

// a note that leads somewhere is its words to tap, which goes there (SC2)
({ p } = await open((v) => ({ ...v, notes: [{ ...note("card", "card", v.cards[0]!.card), leads: { to: "tab", id: v.screens.at(-1)!.screen } }] })));
await beside("card", `[data-card="${quiet.view.cards[0]!.card}"]`);
const way = noteBox().querySelector(".note-words .way");
assert.equal(way?.textContent, `About ${quiet.view.cards[0]!.card}.`);
press(way!);
await wait(20);
assert.ok(p.server.looked.includes("card"), "following it dismisses it");
