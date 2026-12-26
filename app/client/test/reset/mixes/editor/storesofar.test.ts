// A store's line in a job's open row in the mix editor, beside what the store holds now and the rate the edit gives it. The figures are those of one
// reply of a play, at its first mix, put on a made-up store.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, wait } from "../../page";
import { add, one, press } from "./helpers";

interface Then { rate: number; fills?: number; empties?: number; wasted?: number }

async function row(cap: number, now: { value: number; rate: number; limit: number | null }, then: Then): Promise<{ until: string; rate: string }> {
  const shown = payload<Wire["Shown"]>("quiet");
  const { view } = shown;
  view.mixes = [];
  const store = { ...view.stores.find((s) => s.now)!, cap, fills_at: null, empties_at: null, now: { since: view.at, ...now } };
  view.stores = [store];
  const at = (s: number | undefined): number | null => (s === undefined ? null : view.at + s);
  const waste = then.wasted === undefined ? [] : view.cards.map((c) => ({ store: store.store, name: store.name, one: null, card: c.card, wasted: then.wasted! }));
  const got: Wire["Preview"] = {
    kind: "preview", until_at: view.at + 1_209_600, whole: true, bar: view.bar, landings: [], goals: [], skill_levels: [], mix_names: [],
    rows_full: waste.length ? [{ owner: view.days[0]!.owner, full: waste }] : [],
    stores_after: [{ store: store.store, rate: then.rate, day_rate: null, fills_at: at(then.fills), empties_at: at(then.empties) }],
  };
  const p = await page(["quiet"], (server) => { server.open = () => Promise.resolve(shown); server.preview = () => Promise.resolve(got); });
  press(one(p, ".th-edit"));
  add(p);
  await wait(200);
  const [left, right] = one(p, ".mt-does > li").children;
  return { until: left!.textContent.replace(store.name, "").replace(/^,? /, ""), rate: right!.textContent };
}

// full now, and the forecast has it filling again later: the line says that it is full, and what goes to waste
const fed = await row(43_200_000, { value: 43_200_000, rate: 0, limit: null }, { rate: 0, fills: 270, wasted: 300_000 });
assert.equal(fed.until, "full");
assert.ok(fed.rate.endsWith("wasted"), fed.rate);
// full now with nothing coming in
assert.equal((await row(3_600_000, { value: 3_600_000, rate: 0, limit: null }, { rate: 0 })).until, "full");
// rising to full
assert.equal((await row(43_200_000, { value: 10_800_000, rate: 0, limit: null }, { rate: 360_000, fills: 90 })).until, "full in 2 minutes");
// falling
assert.equal((await row(43_200_000, { value: 43_116_000, rate: -6_000, limit: 0 }, { rate: -6_000, empties: 7187 })).until, "empty in 2 hours");
// empty, and nothing coming in
assert.equal((await row(43_200_000, { value: 0, rate: 0, limit: null }, { rate: 0 })).until, "empty");
// empty now and filled by the edit
assert.equal((await row(43_200_000, { value: 0, rate: 0, limit: null }, { rate: 720_000, fills: 60 })).until, "full in 1 minute");
// still, with some held
assert.equal((await row(7_200_000, { value: 3_600_000, rate: 0, limit: null }, { rate: 0 })).until, "steady");
