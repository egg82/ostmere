// The drawn map (SC34), a road's page (SC35) and the Rim screen (SC36), on their payloads.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import { within } from "../../src/reset/places/map";
import { Opened } from "../../src/reset/shell/fresh";
import { pageOf } from "../../src/reset/talk/leads";
import type { FakeEl } from "../fake-dom";
import { changed, page, payload, wait, type Page } from "./page";

const view = (name: string): Wire["View"] => payload<Wire["Shown"]>(name).view;
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel}`); return n; };
const texts = (p: Page, sel: string): string[] => all(p, sel).map((n) => n.textContent);
const tab = (p: Page): void => { one(p, '.tab[data-tab="map"]').click(); };
const on = async (name: string): Promise<Page> => { const p = await page([name]); tab(p); return p; };
const marked = (p: Page): (string | undefined)[] => all(p, ".map-name").map((n) => n.dataset["place"]);
/** A sheet's places in the order they are read: from the top, then from the left. */
const readingOrder = (sheet: Wire["View"]["map"][number]): string[] =>
  [...sheet.marks].sort((a, b) => a.y - b.y || a.x - b.x).map((m) => m.place);

// only what the sheets have opened: one sheet and nothing to turn to, and no place that isn't marked on it
let p = await on("map/one");
const single = view("map/one").map[0]!;
assert.equal(one(p, ".drawn-map").hidden, false);
assert.equal(one(p, ".sheet-bar").hidden, true);
assert.equal(all(p, ".sheet-tab").length, 0);
assert.ok(one(p, ".drawn-map .group-title").textContent.startsWith(single.title));
assert.deepEqual(marked(p), readingOrder(single), "a keyboard and a screen reader have them in reading order");
p = await on("place/hard");
assert.equal(one(p, ".drawn-map").hidden, true, "no sheet, no map");

// a name that leads nowhere is writing: no button, no press, and nothing to tab to
p = await on("map/one");
const [word] = all(p, ".map-word");
assert.ok(word && single.names.length > 0);
assert.deepEqual(texts(p, ".map-word"), single.names.map((n) => n.text));
assert.equal(word.tagName.toLowerCase(), "span");
assert.equal(word.style["left"], `${(100 * single.names[0]!.x) / single.picture.width}%`);
word.click();
assert.equal(all(p, ".visit-page").length, 0);
assert.ok(/\.map-words \{[^}]*pointer-events: none/.test(readFileSync("src/reset/css/map.css", "utf8")));
assert.equal(one(p, ".drawn-map .picture-drawn").getAttribute("aria-label"), single.picture.shows, "read out as the sheet says it, with no time of day");

// writing near an edge is pushed back onto the sheet whole, never broken inside a word, and stands clear of the hide's edge
assert.deepEqual([within(4, 60, 360, 10), within(355, 60, 360, 10), within(180, 60, 360, 10)], [40, 320, 180]);
assert.equal(within(20, 400, 360, 10), 180, "one that is too wide stands in the middle");
const sheetRules = readFileSync("src/reset/css/map.css", "utf8");
assert.ok(/\.map-word \{[^}]*min-width: min-content[^}]*overflow-wrap: normal/.test(sheetRules));
assert.ok(/\.drawn-map > h2\.group-title \{[^}]*padding-inline: 1rem/.test(sheetRules), "the title begins where the tabs over it do");

// the Rim is the outline of its parts together, and each cairn's lamp is a small mark that isn't pressed
p = await page(["map/one"], (server) => {
  const open = server.open;
  server.open = async () => {
    const got = await open();
    if (got.kind !== "view") return got;
    const rim = [{ points: [{ x: 10, y: 20 }] }, { points: [{ x: 10, y: 20 }, { x: 30, y: 40 }] }];
    const dunes = true;
    return { ...got, view: { ...got.view, map: got.view.map.map((s) => ({ ...s, rim, dunes, lamps: [{ x: 5, y: 6, lamp: "unlit" as const }] })) } };
  };
});
tab(p);
assert.deepEqual(all(p, ".rim-part").map((n) => [n.getAttribute("d"), n.getAttribute("stroke-width")]),
  [["M10 20 h0", "98"], ["M10 20 L30 40", "98"], ["M10 20 h0", "90"], ["M10 20 L30 40", "90"],
    ["M10 20 h0", "134"], ["M10 20 L30 40", "134"], ["M10 20 h0", "110"], ["M10 20 L30 40", "110"]],
  "all the wide ones before any narrow one; then the dunes, a band 6 to 18 outside the Rim's own line");
assert.deepEqual(one(p, ".map-over").children.map((n) => n.tagName), ["mask", "rect", "pattern", "mask", "rect", "circle"],
  "the dunes lie over nothing that is pressed or lit: each band a mask and what it shows, and the lamps last");
assert.equal(all(p, ".map-lamp.unlit").length, 1);
assert.equal(one(p, ".map-over").getAttribute("aria-hidden"), "true");

// every sheet that has opened, one at a time
const five = view("map/all").map;
p = await on("map/all");
assert.deepEqual(all(p, ".sheet-tab").map((n) => n.dataset["sheet"]), five.map((s) => s.sheet));
assert.deepEqual(marked(p), readingOrder(five[0]!));
all(p, ".sheet-tab")[2]!.click();
assert.ok(one(p, ".drawn-map .group-title").textContent.startsWith(five[2]!.title));
assert.deepEqual(marked(p), readingOrder(five[2]!));

// what has just come is marked until it is seen: the tab, the sheet and the place on it
p = await page(["map/new_ground"]);
assert.ok(one(p, '.tab[data-tab="map"] .tab-new').textContent.startsWith("1"));
tab(p);
assert.ok(one(p, ".drawn-map .group-title").textContent.startsWith(view("map/new_ground").map[1]!.title), "the new one is in front");
assert.equal(all(p, ".drawn-map .group-title .news").length, 1);
assert.equal(all(p, '.map-name[data-place="l2"] .news').length, 1);
assert.ok(p.server.looked.includes("n2"));
assert.equal(one(p, '.tab[data-tab="map"] .tab-new').hidden, true);
all(p, ".sheet-tab")[0]!.click();
all(p, ".sheet-tab")[1]!.click();
assert.equal(all(p, ".drawn-map .news .news, .drawn-map .group-title .news, .sheet-tab .news").length, 0);

// ground that grows on a sheet already looked at is new again
const told: string[][] = [];
const seen = new Opened({ look: (r: { other_ids?: string[] }) => { told.push(r.other_ids ?? []); return Promise.resolve(); } } as never);
seen.open("n1", true);
assert.equal(seen.marked("n1", true), false);
assert.equal(seen.marked("n1", false), false);
assert.equal(seen.marked("n1", true), true);

// what is opened together is told in one request, each thing once: a request for each of eight stores was more than the server took
told.length = 0;
seen.openAll([["s1", true], ["s2", false], ["s3", true], ["s1", true]]);
assert.deepEqual(told, [["s1", "s3"]]);

// a place on the map is something to tap: its page opens over the map, and Back returns to it
p = await on("map/one");
one(p, '.map-name[data-place="l1"]').click();
assert.ok(one(p, ".visit-page .screen-title").textContent.startsWith("The mill at Farthing Bottom"));
one(p, ".visit-page > .foot-bar > button").click();
await wait(10);
assert.equal(all(p, ".visit-page").length, 0);
assert.equal(all(p, ".drawn-map").length, 1);

// a road's page: where the raid would go, what it would take, what guards it and what each guard costs, in that order
const roadPage = async (name: string, id: string): Promise<Page> => {
  const got = await on(name);
  one(got, `.road-row[data-road="${id}"]`).click();
  return got;
};
const order = (got: Page): string[] =>
  all(got, ".raid-where, .raid-takes, .raid-unguarded, .guard-name, .guard-cost").map((n) => n.className);
p = await roadPage("map/road", "r1");
assert.equal(one(p, ".road-page .screen-title").textContent, "The bridge road");
assert.equal(one(p, ".raid-where").textContent, "It would go for The mill at Farthing Bottom.", "a forecast, not a promise");
assert.deepEqual(texts(p, ".raid-takes"), ["It would take 14 biscuits.", "It would take 3 red paint."]);
assert.deepEqual(order(p), ["raid-where", "raid-takes", "raid-takes", "guard-name", "guard-cost", "guard-name", "guard-cost", "guard-name", "guard-cost"]);
assert.deepEqual(texts(p, ".guard-name"), ["Guarded by A lamp on the bridge", "Somebody sitting up with the dog", "A gate across the road"]);
assert.equal(texts(p, ".guard-cost")[1], "Guarding costs 5 biscuits, 3 red paint");
one(p, ".raid-where .way").click();
assert.ok(all(p, ".visit-page .screen-title").at(-1)!.textContent.startsWith("The mill"), "the place it names is a tap away");
p = await roadPage("map/road", "r2");
assert.equal(all(p, ".raid-unguarded").length, 1);
p = await roadPage("map/road_no_cost", "r1");
assert.equal(all(p, ".guard-name").length, 3);
assert.equal(all(p, ".guard-cost").length, 0, "no cost where the payload has none");
assert.deepEqual(pageOf(view("map/road"), { to: "road", id: "r1", words: "the bridge" }), { page: "road", id: "r1" });
assert.equal(pageOf(view("map/road"), { to: "road", id: "r9", words: "no road" }), null);
// the sheets' words stand on the road's page, and where no forecast is known nothing is said of one
p = await page(["map/road"], (server) => {
  const open = server.open;
  server.open = async () => changed(await open(), (v) => ({ ...v,
    roads: v.roads.map((r) => ({ ...r, raids: null, loses: [], guards: [], posted: ["Nobody is looking."], forecast: false })) }));
});
tab(p);
one(p, '.road-row[data-road="r1"]').click();
assert.deepEqual(texts(p, ".road-words"), ["Nobody is looking."]);
assert.deepEqual(order(p), []);
assert.equal(one(p, ".road-page .group-title").hidden, true);

// the Rim: a bar for each place, both numbers on each, the one that goes short first at the top and named
const rim = async (name: string, change: Parameters<typeof page>[1] = () => undefined): Promise<Page> => {
  const got = await page([name], change);
  tab(got);
  one(got, ".to-rim").click();
  return got;
};
p = await on("map/rim_full");
assert.equal(one(p, ".to-rim").textContent, "The Rim New");
one(p, ".to-rim").click();
const full = view("map/rim_full");
assert.ok(p.server.looked.includes("needs"));
assert.equal(all(p, ".rim-bar").length, full.needs.length);
assert.ok(texts(p, ".rim-name")[0]!.startsWith("Cooper's Lane"), "the soonest short is first");
assert.deepEqual(texts(p, ".rim-first"), ["Cooper's Lane goes short first."]);
assert.equal(texts(p, ".rim-count.arrived")[1], "Arrived: 62");
assert.equal(texts(p, ".rim-count.on-road")[1], "On the road: 12");
assert.equal(all(p, ".rim-fill.arrived")[1]!.style["width"], `${(100 * 62) / 90}%`);
assert.equal(all(p, ".rim-fill.on-road")[1]!.style["width"], `${(100 * 12) / 90}%`);
assert.deepEqual(texts(p, ".rim-words > p"), [...full.rim_top, ...full.rim_under]);
// told apart by more than colour: what is on the road is striped, what has arrived is solid
const css = readFileSync("src/reset/css/map.css", "utf8");
assert.ok(/\.rim-fill\.on-road \{ background: repeating-linear-gradient\(/.test(css));
assert.ok(/\.rim-fill\.arrived \{ background: var\(--ink-hi\); \}/.test(css));
// its words aren't also notes on it
p = await rim("map/rim_full", (server) => {
  const open = server.open;
  server.open = async () => {
    const got = await open();
    if (got.kind !== "view") return got;
    return { ...got, view: { ...got.view, notes: [{ line: "x1", text: got.view.rim_top[0]!, beside: null, links: [], leads: null }] } };
  };
});
assert.equal(all(p, ".rim-page").length, 1);
assert.equal(all(p, ".note").length, 0);
// after the ending
p = await rim("map/rim_ended");
assert.deepEqual(texts(p, ".rim-first"), ["No place goes short."]);
assert.equal(all(p, ".rim-bar").length, 3);
