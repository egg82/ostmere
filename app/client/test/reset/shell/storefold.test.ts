// The phone's fold over many still stores on the town's page (SC46): a New store inside it has not been seen while it is shut, and what
// leads to a store opens the fold that holds it.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import type { FakeEl } from "../../fake-dom";
import { changed, page, until, type Page } from "../page";

type View = Wire["View"];

/** Every town store still, the last New; the goal leads to that one. */
const change = (got: View): View => {
  const view = structuredClone(got);
  view.stores = view.stores.filter((s) => s.at_place === null).map((s) => Object.assign(s, { sources: [], wants: [], went_out: [], fills_at: null, empties_at: null, new: false,
    now: { ...s.now!, value: 3600000, rate: 0, limit: null } }));
  view.stores.at(-1)!.new = true;
  view.goal = { text: "g", links: [{ to: "store", id: view.stores.at(-1)!.store, words: "g" }], tallies: [] };
  return view;
};

const seen: string[] = [];
const up = async (): Promise<Page> => {
  seen.length = 0;
  const p = await page(["head/hard"], (server) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
    const open = server.open.bind(server), look = server.look.bind(server);
    server.open = async () => changed(await open(), change);
    server.look = (request) => { seen.push(...request.other_ids); return look(request); };
  });
  p.root.querySelector('.tab[data-tab="town"]')!.click();
  return p;
};
const inPage = (p: Page, sel: string): FakeEl => p.root.querySelector(`.place-page ${sel}`)!;

let p = await up();
const last = p.held.view!.stores.at(-1)!.store;
assert.equal(inPage(p, ".store-still").hidden, true, "the case is a shut fold");
assert.ok(!seen.includes(last), "what is folded away has not been seen");
inPage(p, ".store-more").click();
await until(() => seen.includes(last));
assert.ok(seen.includes(last), "opened, it has");

p = await up();
p.root.querySelector(".goal-line")!.click();
await until(() => !inPage(p, ".store-still").hidden);
assert.equal(inPage(p, ".store-still").hidden, false, "the fold opens for the store that is led to");
assert.equal(inPage(p, `.store-row[data-store="${last}"]`).scrolls.length, 1);
