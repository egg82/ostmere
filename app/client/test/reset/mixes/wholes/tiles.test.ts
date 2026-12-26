// On a wide page the tiles of what can be added are up by themselves only on a new mix that is empty (827): picking somebody else goes
// by their own mix, and tiles that the player opened stay until they close them or pick another person or mix.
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
const tap = (p: Page): void => { press(one(p, ".mt-add")); };

// somebody with no mix: theirs is new and empty. Back on a mix with jobs in it the tiles are down again
let p = await up({ active: null, running: null, job_parts: [] });
assert.equal(adding(p), false);
turn(p, them);
assert.deepEqual([adding(p), rows(p).length], [true, 0]);
press(p.root.querySelector(".mix-tile")!);
assert.deepEqual([adding(p), rows(p).length], [true, 1], "they stay for a second pick");
turn(p, me);
assert.equal(adding(p), false);

// a new mix that opens with their lines in it is not empty
p = await up({ active: null, running: null, job_parts: [{ card, share: 6000 }] });
turn(p, them);
assert.deepEqual([adding(p), rows(p).length], [false, 1]);
newMix(p);
assert.deepEqual([adding(p), rows(p).length], [false, 1]);

// opened by the player: up until they close them, or pick another person or mix
p = await up({});
tap(p);
assert.equal(adding(p), true);
tap(p);
assert.equal(adding(p), false);
tap(p);
turn(p, them);
assert.equal(adding(p), false, "another person");
tap(p);
turn(p, me);
assert.equal(adding(p), false);
newMix(p);
assert.equal(adding(p), true, "a new mix of one's own is empty");
edit(p, shown.view.mixes[0]!.name);
assert.equal(adding(p), false, "another mix");

// on a phone too, a new mix that opens with their lines in it has no tiles up; an empty one of one's own has them as before
p = await up({ active: null, running: null, job_parts: [{ card, share: 6000 }] }, false);
turn(p, them);
newMix(p);
assert.deepEqual([adding(p), rows(p).length], [false, 1], "asked for on a phone");
turn(p, me);
newMix(p);
assert.deepEqual([adding(p), rows(p).length], [true, 0]);
