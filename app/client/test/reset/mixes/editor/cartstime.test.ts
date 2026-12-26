// 707: a store taken of in loads has the times the view counts, on both sides of an edit: none where the view has none, whatever the
// rate, and never "about", since no pace of a day is in them.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, payload, wait } from "../../page";
import { nudge, one, press, rows } from "./helpers";

const DAY = 86_400;
const shown = payload<Wire["Shown"]>("mixes/small"), given = payload<Wire["Preview"]>("mixes/small_after");
const at = shown.view.at;

async function row(empties: number | null): Promise<string> {
  const store = shown.view.stores.find((s) => s.store === "s00")!;
  const when = empties === null ? null : at + empties;
  const got: Wire["Preview"] = { ...given, until_at: at + DAY, rows_full: [], landings: [], skill_levels: [], stores_after: given.stores_after.map((s) => (s.store === "s00" ? { ...s, rate: -3000, day_rate: null, fills_at: null, empties_at: when } : s)) };
  const carted = changed(shown, (v) => ({ ...v, stores: v.stores.map((s) => (s === store ? { ...s, cap: 3_600_000_000, carted: -4000, fills_at: null, empties_at: when, now: { since: at, value: 1_800_000_000, rate: 1000, limit: 3_600_000_000 } } : s)) }));
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    server.open = () => Promise.resolve(carted);
    server.preview = () => Promise.resolve(got);
  });
  press(one(p, ".th-edit"));
  await wait(400);
  nudge(p, 0, "less");
  await wait(400);
  return rows(p)[0]!.querySelector(".mt-does > li")!.textContent.replace(store.name, "");
}

const none = await row(null);
assert.ok(none.includes("\u22123") && !/empty|full|over|about/.test(none), none);

const late = await row(3 * DAY);
assert.ok(late.includes("empty") && late.includes("3 days") && !late.includes("about"), late);
