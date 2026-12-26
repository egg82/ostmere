// A wide page's one line for a store: under the strip, as a phone's (SC78), and the only thing said of stores outside their tab. The soonest out
// comes first, a tap opens that store's row on the Stores tab, and as it comes nothing in the panel beside it moves.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Store = Wire["Store"];
const got = payload<Wire["Shown"]>("map/all").view, HOUR = 3600;
const town = got.stores.filter((s) => s.rated && !s.at_place && s.now), l1 = got.places.find((p) => p.place === "l1")!;
const [a, b] = town as [Store, Store];
const base = (s: Store, value: number, rate: number, more: Partial<Store>): Store =>
  ({ ...s, cap: null, untimed: false, fills_at: null, empties_at: null, sources: [], wants: [], went_out: [], ...more, now: { ...s.now!, value, rate } });
const falls = (s: Store, inSeconds: number, more: Partial<Store> = {}): Store => base(s, 1e9, -1, { empties_at: got.at + inSeconds, ...more });
const empty = (s: Store, drawn: boolean): Store => base(s, 0, 0, { wants: drawn ? [{ source: "x", name: "a source", rate: -100 }] as Store["wants"] : [] });
const view = (stores: Store[]): View => ({ ...got, scene: null, home: [], ended: [], talk: [], stores });

let moved = 0;
const p = await page(["map/all"], (s) => {
  Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => { moved += 1; } });
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view([falls(a, 5 * HOUR)]));
});
const show = async (stores: Store[]): Promise<void> => { p.held.take({ kind: "view", view: view(stores) } as Wire["Shown"]); await wait(20); };
const line = (at: Page = p): FakeEl => at.root.querySelector(".low-line")!;
const tab = async (id: string): Promise<void> => { p.root.querySelector(`.tab[data-tab="${id}"]`)!.click(); await wait(20); };

assert.equal(line().hidden, true, "five hours are no hurry");
await show([empty(a, false)]);
assert.equal(line().hidden, true, "nothing draws on it");
await show([falls(a, HOUR - 60), falls(b, HOUR - 600)]);
assert.deepEqual([line().hidden, line().dataset["store"]], [false, b.store], "the soonest");
await show([falls(b, 60), empty(a, true)]);
assert.equal(line().dataset["store"], a.store, "one that is out already comes before");
// 707: in the hour before a cart that takes all there is, though the amount rises meanwhile
await show([base(a, 1e9, 1000, { carted: -4000, empties_at: got.at + 1800 })]);
assert.deepEqual([line().hidden, line().dataset["store"]], [false, a.store], "a cart will take it all");

const left = p.root.querySelector(".left")!.children;
assert.equal(left[left.indexOf(p.root.querySelector(".strip")!) + 1], line(), "it stands under the strip");
const said = (): number => p.root.querySelector(".left")!.querySelectorAll(".store-row").length;
for (const id of ["work", "town", "stores"]) { await tab(id); assert.equal(said(), 0, id); }
await tab("work");
p.root.querySelector(".th-edit, .tq-side")!.click();
await wait(20);
assert.deepEqual([p.root.querySelector(".mix-page") !== null, said(), line().hidden], [true, 0, false], "beside the mix editor");

// from there, to the row of the place it is in, not the town's of the same name
await show([falls(a, 5 * HOUR), falls(a, 60, { at_place: { id: "l1", name: l1.name } as Store["at_place"] })]);
line().click();
await wait(20);
const row = fakeDocument.activeElement!.closest(".store-row")!;
assert.equal(row.querySelector("button")!.getAttribute("aria-expanded"), "true");
assert.deepEqual([row.dataset["store"], row.closest(".store-group")!.querySelector(".group-title")!.textContent], [a.store, l1.name]);
assert.equal(moved, 0);

// the picture's size is its own: no rule of it asks what stands under it
const css = readFileSync("src/reset/css/frame.css", "utf8"), sizes = css.split("\n").filter((l) => /\.looking-box \{[^}]*height:/.test(l));
assert.deepEqual([sizes.length, sizes.some((l) => /:has\(/.test(l))], [1, false]);
