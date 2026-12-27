// SC46: a find stands among the still stores, after the others, and with none left it isn't there.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { kept, orderOf } from "../../../src/reset/head/storeorder";
import { storesListed } from "../../../src/reset/shell/parts";
import type { View } from "../../../src/reset/shell/screen";
import { payload } from "../page";

const store = (name: string, have: number, find: boolean): View["stores"][number] => ({
  store: name, name, at_place: null, new: false, now: { since: 0, value: have, rate: 0, limit: null }, cap: find ? null : 9e6, fills_at: null, empties_at: null,
  sources: [], wants: [], made_by: [], split: [], held_by: [], rated: true, rounded_up: false, find, went_out: [], wolves: null, drains: [], rate_until: null, carted: 0,
});
const base = payload<Wire["Shown"]>("thirty_cards").view;
const of = (stores: View["stores"]): View => ({ ...base, stores });
const view = of([store("beams", 3e6, true), store("roots", 0, false), store("seed", 0, true), { ...store("caps", 0, true), now: null }]);

const listed = storesListed(view);
assert.deepEqual(listed.map((s) => s.store), ["beams", "roots"]);
const order = orderOf(view, listed, view.at);
assert.deepEqual(order, { rows: [], still: ["/roots", "/beams"] });
// one that comes later stands before the finds too
const later = of([...view.stores, store("poles", 1e6, false)]);
assert.deepEqual(kept(order, later, storesListed(later), view.at).still, ["/roots", "/poles", "/beams"]);
