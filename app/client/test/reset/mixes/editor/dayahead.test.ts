// SC40: before an edit and after it are worked out in the same way. Of the mix that is on too, what stood before is what was
// foretold of it as saved, and not the view's count.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, wait } from "../../page";
import { all, nudge, one, press } from "./helpers";

const DAY = 86_400;
const p = await page(["mixes/small", "mixes/small_after"], (server) => {
  const opened = server.open.bind(server), preview = server.preview.bind(server);
  server.open = async () => changed(await opened(), (v) => ({ ...v, stores: v.stores.map((s) => (s.now ? { ...s, untimed: false, fills_at: v.at + 7200, empties_at: null } : s)) }));
  server.preview = async (request) => {
    const got = await preview(request) as Wire["Preview"], { view } = await server.open() as Wire["Shown"];
    const fills_at = view.at + (request.as_saved ? 3 : 5) * DAY;
    return { ...got, until_at: view.at + DAY, rows_full: [], stores_after: view.stores.map((s) => ({ store: s.store, rate: request.as_saved ? 1000 : 2000, day_rate: null, fills_at, empties_at: null })) };
  };
});
press(all(p, ".th-edit")[0]!);
await wait(200);
nudge(p, 0, "more");
await wait(200);
const line = one(p, "li.mt.open .mt-does > li > span").textContent;
assert.ok(/full in now about 3 .*after about 5 days$/.test(line), line);
