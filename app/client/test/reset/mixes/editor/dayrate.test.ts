// SC40: beside an "about" time the rate is that day's average, before and after the edit alike, so a store that falls now and fills
// at a stroke doesn't read both ways. Within the look nothing changes, and what the view counts past it stands beside no answer.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, payload, wait } from "../../page";
import { nudge, one, press, rows } from "./helpers";

const DAY = 86_400;
type Then = Omit<Wire["StoreAfter"], "store">;
const shown = payload<Wire["Shown"]>("mixes/small"), given = payload<Wire["Preview"]>("mixes/small_after");
const at = shown.view.at;

/** The first job's store, falling by one an hour now, as its open row writes it. */
async function row(asSaved: Then | "lost", edited: Then): Promise<string> {
  const store = shown.view.stores.find((s) => s.store === "s00")!;
  const got = (then: Then): Wire["Preview"] => ({ ...given, until_at: at + DAY, rows_full: [], landings: [], skill_levels: [], stores_after: given.stores_after.map((s) => (s.store === "s00" ? { ...s, ...then } : s)) });
  const falling = changed(shown, (v) => ({ ...v, stores: v.stores.map((s) => (s === store ? { ...s, cap: 3_600_000_000, carted: 0, fills_at: null, empties_at: at + 500 * 3600, now: { since: at, value: 1_800_000_000, rate: -1000, limit: 0 } } : s)) }));
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    server.open = () => Promise.resolve(falling);
    server.preview = (request) => (request.trying.some((a) => a.kind === "save_mix") ? Promise.resolve(got(edited)) : asSaved === "lost" ? Promise.reject(new Error("lost")) : Promise.resolve(got(asSaved)));
  });
  press(one(p, ".th-edit"));
  await wait(400);
  nudge(p, 0, "less");
  await wait(400);
  return rows(p)[0]!.querySelector(".mt-does > li")!.textContent.replace(store.name, "");
}

const then = (rate: number, day_rate: number | null, fills: number | null, empties: number | null): Then =>
  ({ rate, day_rate, fills_at: fills === null ? null : at + fills, empties_at: empties === null ? null : at + empties });

const about = await row(then(-1000, 500, 40 * DAY, null), then(-1000, 1000, 20 * DAY, null));
assert.ok(about.includes("about") && about.includes("+0.5") && about.includes("+1 an") && !about.includes("\u2212"), about);

// within the look it is this moment's rate, though the answer has an average for another time
const near = await row(then(-1000, null, null, 7200), then(-2000, null, null, 3600));
assert.ok(near.includes("\u22121 ") && near.includes("\u22122 an") && !near.includes("about"), near);

// with the mix as saved not yet foretold (and this mix on or not), no rate or time counted otherwise stands beside the average
const alone = await row("lost", then(-1000, 1000, 20 * DAY, null));
assert.ok(alone.includes("+1 an") && !alone.includes("\u22121") && !alone.includes("\u2192"), alone);
