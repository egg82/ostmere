// A rate under 0.01 an hour (design, 676): a store's figures write it "<0.01" with its sign, and the mix editor leaves it out.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { writeRate } from "../../../../src/reset/head/rates";
import { storeLine } from "../../../../src/reset/mixes/editor/does";
import type { ScreenContext } from "../../../../src/reset/shell/screen";
import { install } from "../../../fake-dom";
import { payload } from "../../page";

install();
const { view } = payload<Wire["Shown"]>("quiet");
const at = view.at;
const ctx = { now: () => at, word: (id: string) => id } as ScreenContext;
assert.deepEqual([4, -4, 9, -9, 10].map(writeRate), ["+<0.01", "\u2212<0.01", "+<0.01", "\u2212<0.01", "+0.01"]);

const store = (rate: number): Wire["Store"] => ({
  ...view.stores.find((s) => s.now)!, cap: 43_200_000, untimed: false, fills_at: at + 3600, empties_at: null,
  now: { since: at, value: 0, rate, limit: 43_200_000 },
});
const right = (rate: number): string => storeLine(ctx, { view, owner: "player", was: "view", after: null }, store(rate), null, false)
  .right.map((n) => (typeof n === "string" ? n : n.textContent)).join("");
assert.equal(right(4), "");
assert.ok(right(1000).startsWith("+1"), right(1000));
