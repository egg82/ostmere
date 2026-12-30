// The jobs to add (SC38): always up on a wide page, with no button for them, and behind "Add job" on a phone unless the mix is empty.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { RAIL } from "../../../../src/ui/layout";
import { choose, page, payload, type Page } from "../../page";
import { adding, edit, newMix, one, press, rows } from "../editor/helpers";

const shown = payload<Wire["Shown"]>("mixes/small");
const [me, them] = shown.view.days.map((d) => d.owner) as [string, string];
const card = shown.view.cards.find((c) => c.mixable && c.most === 0)!.card;

/** `theirs`: what is changed of the second person's day. */
const up = async (theirs: Partial<Wire["Day"]>, wide = true): Promise<Page> => {
  const got = structuredClone(shown);
  got.view.days = got.view.days.map((d) => (d.owner === them ? { ...d, ...theirs } : d));
  got.view.cards = got.view.cards.map((c) => (c.card === card ? { ...c, stages: [] } : c));
  const p = await page(["mixes/small"], (server) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: wide && q === RAIL, addEventListener: () => undefined }) });
    server.open = () => Promise.resolve(got);
  });
  press(one(p, ".th-edit"));
  return p;
};
const turn = (p: Page, owner: string): void => { choose(p, ".mix-head .head-pick", owner); };
const button = (p: Page): boolean => !one(p, ".mt-add").hidden;
const tap = (p: Page): void => { press(one(p, ".mt-add")); };

// a wide page has them up for every mix, and nothing to open them with
let p = await up({});
for (const go of [() => undefined, () => { turn(p, them); }, () => { turn(p, me); newMix(p); }, () => { edit(p, shown.view.mixes[0]!.name); }]) {
  go();
  assert.deepEqual([adding(p), button(p)], [true, false]);
}

// a phone has them behind the button, but for a mix with nothing in it
p = await up({ active: null, running: null, job_parts: [] }, false);
assert.deepEqual([adding(p), button(p)], [false, true]);
turn(p, them);
assert.deepEqual([adding(p), button(p), rows(p).length], [true, false, 0]);
press(p.root.querySelector(".mix-tile")!);
assert.deepEqual([adding(p), button(p), rows(p).length], [true, true, 1], "they stay for a second pick");
tap(p);
assert.equal(adding(p), false);
tap(p);
assert.equal(adding(p), true);
turn(p, me);
assert.equal(adding(p), false, "another person's mix with jobs in it");

// a new mix that opens with their lines in it is not empty
p = await up({ active: null, running: null, job_parts: [{ card, share: 6000 }] }, false);
turn(p, them);
newMix(p);
assert.deepEqual([adding(p), button(p), rows(p).length], [false, true, 1]);
turn(p, me);
newMix(p);
assert.deepEqual([adding(p), button(p), rows(p).length], [true, false, 0]);
