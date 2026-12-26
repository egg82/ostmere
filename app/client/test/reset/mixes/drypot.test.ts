// A store that the server marks as untimed (the pot is dry and its rate is about to change) is said to fill or empty nowhere:
// not in the head's stores or the town's page, and not in the mix editor's rows with nothing changed. A changed mix has its
// forecast's times.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { lasts, pressing } from "../../../src/reset/head/rates";
import { side } from "../../../src/reset/mixes/editor/does";
import type { ScreenContext } from "../../../src/reset/shell/screen";
import { payload } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const at = view.at;
const ctx = { now: () => at, word: (id: string) => id } as ScreenContext;
const cap = 43_200_000;
const store = (untimed: boolean, rate: number, value: number, times: { fills_at?: number; empties_at?: number } = {}): Wire["Store"] => ({
  ...view.stores.find((s) => s.now)!, cap, rated: true, untimed, fills_at: null, empties_at: null, ...times,
  now: { since: at, value, rate, limit: rate > 0 ? cap : 0 },
});
const until = (s: Wire["Store"], after: Wire["Preview"] | "view" = "view"): string => side(ctx, s, after).until.word;
const falling = (untimed: boolean): Wire["Store"] => store(untimed, -1000, 3_600_000, { empties_at: at + 3600 });
const rising = (untimed: boolean): Wire["Store"] => store(untimed, 1000, 0, { fills_at: at + 3600 });

for (const s of [falling, rising]) {
  assert.ok(lasts(ctx, s(false)) && until(s(false)), "a timed store says when");
  assert.equal(until(s(true)), "");
}
assert.equal(lasts(ctx, falling(true)), null);
assert.equal(pressing(ctx, { ...view, stores: [falling(true)] }), null);
assert.equal(until(store(true, -1000, 3_600_000)), "", "nor is a time counted from the rate");
// what is so now is still said
assert.deepEqual([lasts(ctx, store(true, -1000, 0))?.shape, lasts(ctx, store(true, 1000, cap))?.shape], ["empty", "full"]);
assert.deepEqual([until(store(true, -1000, 0)), until(store(true, 1000, cap))], ["store_empty", "full"]);
// a changed mix
const s = falling(true);
const after: Wire["Preview"] = {
  kind: "preview", until_at: at + 86_400, whole: true, bar: view.bar, landings: [], goals: [], rows_full: [], skill_levels: [], mix_names: [],
  stores_after: [{ store: s.store, rate: -2000, day_rate: null, fills_at: null, empties_at: at + 1800 }],
};
assert.equal(until(s, after), "empties");
