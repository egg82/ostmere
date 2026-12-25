// A road's page (SC35) and the roads under the map, on their payloads.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { pageOf } from "../../../src/reset/talk/leads";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type Road = Wire["View"]["roads"][number];

const view = (name: string): Wire["View"] => payload<Wire["Shown"]>(name).view;
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel}`); return n; };
const texts = (p: Page, sel: string): string[] => all(p, sel).map((n) => n.textContent);

/** The map tab, with each road of the payload changed. */
const map = async (name: string, change: (r: Road) => Road = (r) => r): Promise<Page> => {
  const p = await page([name], (server) => {
    const open = server.open;
    server.open = async () => changed(await open(), (v) => ({ ...v, roads: v.roads.map(change) }));
  });
  one(p, '.tab[data-tab="map"]').click();
  return p;
};
const roadPage = async (id: string, change?: (r: Road) => Road, name = "map/road"): Promise<Page> => {
  const p = await map(name, change);
  one(p, `.road-row[data-road="${id}"]`).click();
  return p;
};
const SAID = ".road-words, .raid-where, .raid-turned, .raid-takes, .raid-guard, .raid-unguarded, .guard-name, .guard-cost";
const order = (p: Page): string[] => all(p, SAID).map((n) => n.className);

const [bridge, quay] = view("map/road").roads.map((r) => r.name) as [string, string];

// where it would go, what it would take, what guards it and what each paid guard costs, in that order
let p = await roadPage("r1");
assert.equal(one(p, ".road-page .screen-title").textContent, "The bridge road");
assert.equal(one(p, ".raid-where").textContent, "It would go for the wood carts.", "a forecast, not a promise");
assert.deepEqual(texts(p, ".raid-takes"), ["It would take 14 biscuits.", "It would take 3 red paint."]);
assert.deepEqual(order(p), ["raid-where", "raid-takes", "raid-takes", "raid-unguarded", "guard-name", "guard-cost", "guard-name", "guard-cost", "guard-name", "guard-cost"],
  "a guard paid for somewhere else is no guard of this place");
assert.deepEqual(texts(p, ".guard-name"), ["Guard for the food carts", "Iron pins for the carts", "Guard for the wood carts"]);
assert.equal(texts(p, ".guard-cost")[1], "Guarding costs 5 biscuits, 3 red paint");

// turned away stands in place of what it would take, and each thing that stands there has its sentence
p = await roadPage("r2");
assert.deepEqual(order(p), ["raid-where", "raid-turned", "raid-guard", "raid-guard", "guard-name", "guard-cost"]);
assert.equal(one(p, ".raid-turned").textContent, "It would be turned away.");
assert.deepEqual(texts(p, ".raid-guard"), ["Guarded by an escort", "Guarded by lamps"]);
assert.ok(/^Guarding costs 40 [^,]+, 2 hours of work$/.test(one(p, ".guard-cost").textContent), "hours are part of the price");

// after the ending no cost is shown
p = await roadPage("r1", undefined, "map/road_no_cost");
assert.equal(all(p, ".guard-name").length, 3);
assert.equal(all(p, ".guard-cost").length, 0);

// a raid on the camp says only where it goes
p = await roadPage("r1", (r) => ({ ...r, raids: { id: "camp", name: "the mining camp" }, loses: [] }));
assert.deepEqual(order(p), ["raid-where"]);

// a sentence whose word is missing is left out: never a blank, and never "nobody" for a guard that has no name
p = await roadPage("r1", (r) => ({ ...r, raids: { id: "wood", name: null } }));
assert.deepEqual(order(p).slice(0, 3), ["raid-takes", "raid-takes", "raid-unguarded"]);
p = await roadPage("r2", (r) => ({ ...r, standing: r.standing.map((s) => ({ ...s, name: null })), turned: { id: "raid_turned", name: null } }));
assert.deepEqual(order(p), ["raid-where", "guard-name", "guard-cost"]);

// the sheets' words stand on the road's page, and where no forecast is known nothing is said of one
const wordsOnly = (r: Road): Road => ({ ...r, raids: null, loses: [], guards: [], standing: [], turned: null, posted: ["Nobody is looking."], forecast: false });
p = await roadPage("r1", wordsOnly);
assert.deepEqual(order(p), ["road-words"]);
assert.equal(one(p, ".road-page .group-title").hidden, true);

// under the map the heading stands only over the roads that have a forecast, and a road without one says what it is
const listed = (q: Page): string[] => one(q, ".map-ways").children.flatMap((n) =>
  n.hidden ? [] : n.tagName.toLowerCase() === "h2" ? [n.textContent]
    : n.querySelectorAll(".road-row").map((row) => row.textContent));
p = await map("map/road", (r) => (r.road === "r1" ? wordsOnly(r) : r));
assert.deepEqual(listed(p), [`${bridge}Nobody is looking.`, "The next raid", quay]);
p = await map("map/road", (r) => (r.road === "r1" ? { ...wordsOnly(r), posted: [] } : wordsOnly(r)));
assert.deepEqual(listed(p), [`${bridge}Boats on the run`, `${quay}Nobody is looking.`], "the cart picker alone has its setting's name");

assert.deepEqual(pageOf(view("map/road"), { to: "road", id: "r1", words: "the bridge" }), { page: "road", id: "r1" });
assert.equal(pageOf(view("map/road"), { to: "road", id: "r9", words: "no road" }), null);

// what is picked on the page: both of them with what each does, and a tap asks for the small or the big
p = await roadPage("r1");
assert.deepEqual(texts(p, ".road-page .choice-name"), ["Barges", "Skiffs"]);
assert.deepEqual(all(p, ".road-page .choice").map((n) => n.getAttribute("aria-pressed")), ["true", "false"]);
assert.equal(texts(p, ".road-page .choice-effect").length, 2);
all(p, ".road-page .choice")[1]!.click();
await wait(20);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "size_carts", small: true }]);
p = await roadPage("r2");
assert.equal(all(p, ".road-page .choice").length, 0);
assert.ok(all(p, ".road-page .settings").every((n) => n.hidden));
