// A link out of the mix page, then Back: the day again with the same owner and mix, at the same job, its draft as it was (792, SC2).
// A mix that is gone meanwhile, or that this owner can't have any more, is the running one instead.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, choose, page, payload, wait } from "../../page";
import { at, row, send, sheet, tap, type Card } from "../../work/tiles";
import { button, edit, headName, newMix, nudge, one, openAt, press, rows, shares } from "./helpers";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const JOB: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true, hour: { price: [], makes: [] } };
const part = (card: string, share: number): Wire["Part"] => ({ kind: "card", card, share, name: null, finished: false });
const mix = (id: string, name: string, parts: Wire["Part"][]): Wire["Mix"] => ({ ...base.mixes[0]!, mix: id, name, retired: null, parts });
const MIXES = [
  mix("main", "Main", [part("x2", 1000), { kind: "mix", mix: "in", share: 9000 }]),
  mix("in", "In", [part("x0", 4000), part("x3", 6000)]),
  mix("other", "Other", [part("x1", 5000), part("x2", 5000)]),
];
const mine = { ...base.days[0]!, owner: "player", running: "main", active: "main", job: null };
const theirs = { ...mine, owner: "crew", name: "Crew", kind: "crew" as const, running: "other", active: "other" };
let view: Wire["View"] = at([JOB, JOB, JOB], { days: [mine, theirs], mixes: MIXES });

const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
});
/** What the mix page shows, or null where it isn't up. */
const shown = (): unknown => (p.root.querySelector(".mix-page")
  ? { mix: headName(p), whose: one(p, ".mix-page > h1").textContent, job: rows(p)[openAt(p)]?.dataset["part"], shares: shares(p) }
  : null);
/** Out by the page's link to the rules, `meanwhile`, and Back. */
async function away(meanwhile?: Wire["View"]): Promise<void> {
  press(button(p, "Rules"));
  await wait(20);
  assert.equal(p.root.querySelector(".mix-page"), null, "the link stayed in the editor");
  if (meanwhile) { view = meanwhile; send(p, view); await wait(20); }
  history.back();
  await wait(20);
}
const seen: unknown[] = [], want: unknown[] = [];
async function back(): Promise<void> {
  want.push(shown());
  await away();
  seen.push(shown());
}

// in from the card, by the button for the mix inside the running one: its row for that job
await tap(p, "x0");
press(sheet(p, "x0").querySelector(".card-through button")!);
await wait(20);
await back();   // the nested mix
nudge(p, 1, "more");
await back();   // with a draft
edit(p, "Other");
nudge(p, 1, "less");
await back();   // one that isn't running, with its draft
choose(p, ".head-pick", "crew");
edit(p, "Main");
await back();   // another owner's
newMix(p);
press(one(p, ".mix-tile"));
await back();   // a new one, not saved
assert.deepEqual(seen, want);

// gone meanwhile: the running one
choose(p, ".head-pick", "player");
edit(p, "Other");
await away({ ...view, actions: view.actions + 1, mixes: MIXES.filter((m) => m.mix !== "other") });
assert.equal(headName(p), "Main");
// one this owner can't have any more: the running one
view = { ...view, actions: view.actions + 1, mixes: MIXES };
send(p, view);
await wait(20);
edit(p, "Other");
await away({ ...view, actions: view.actions + 1, cards: view.cards.map((c) => (c.card === "x1" ? { ...c, crews_job: true } : c)), days: view.days.map((d) => ({ ...d, kept_out: ["x1"] })) });
assert.equal(headName(p), "Main");

// the card that the first mix was opened from is still where the next Back goes
history.back();
await wait(20);
assert.equal(shown(), null);
assert.equal(row(p, "x0").isConnected, true);
assert.ok(sheet(p, "x0").modal, "not back on the card");
