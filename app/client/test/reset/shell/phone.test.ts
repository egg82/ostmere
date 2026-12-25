// A phone's page (SC78): the strip is there on Work and on Town, "Something new" is under the last card, and a line for a store stands
// under the strip only while one is out or will be within the hour, coming and going with no finger near it (SC22).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { heldAt } from "../../../src/reset/shell/amounts";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("map/all").view;
const view = (more: Partial<View> = {}): View => ({ ...base, home: [], ended: [], talk: [], scene: null, top_line: null, coming: { at: base.at + 600, later: false }, ...more });
const HOUR = 3600;
const held = base.stores.find((s) => s.now !== null && heldAt(s.now, base.at) > 1)!;
const falls = (inSeconds: number): View["stores"] =>
  [{ ...held, cap: null, untimed: false, fills_at: null, empties_at: base.at + inSeconds, now: { ...held.now!, rate: -1 } }];

let scrolledBy = 0, clock = 100_000;
async function up(v: View): Promise<Page> {
  return page(["map/all"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }), scrollBy: (_: number, y: number) => { scrolledBy += y; } });
    const { open } = s;
    s.open = async () => changed(await open.call(s), () => v);
  }, () => clock);
}
const show = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v } as Wire["Shown"]); await wait(20); };
const line = (p: Page): FakeEl => p.root.querySelector(".low-line")!;
const tab = async (p: Page, id: string): Promise<void> => { p.root.querySelector(`.tab[data-tab="${id}"]`)!.click(); await wait(20); };

const p = await up(view({ stores: falls(5 * HOUR) }));

// the countdown is under the page's cards and over its foot, and nowhere over them
const home = p.root.querySelector(".home-screen")!, order = home.children.map((c) => c.className.split(" ")[0]);
assert.ok(order.indexOf("tab-page") < order.indexOf("coming-line") && order.indexOf("coming-line") < order.indexOf("foot"), order.join());
assert.equal(p.root.querySelectorAll(".coming-line").length, 1);

// the strip stays after the opening, and is off the page under the Map and the Book
const strip = p.root.querySelector(".strip")!;
for (const [id, hidden] of [["work", false], ["town", false], ["map", true], ["book", true]] as const) {
  await tab(p, id);
  assert.equal(strip.hidden, hidden, id);
}

// Town: the picture, the stores, the people, the skills
await tab(p, "town");
const parts = p.root.querySelector(".place-page")!.children.map((c) => c.className), stands = ["looking", "stores_here", " here", "skill-list"].map((x) => parts.findIndex((c) => c.includes(x)));
assert.deepEqual(stands, [...stands].sort((x, y) => x - y), parts.join());
await tab(p, "work");

// a store that lasts longer than an hour has no line; one that is out within it has
assert.ok(line(p).hidden);
await show(p, view({ stores: falls(HOUR - 60) }));
assert.ok(!line(p).hidden);
assert.ok(line(p).textContent.includes(held.name));

// a finger that has just pressed something holds it where it is, and it goes 1.5 s later
for (const type of ["pointerdown", "pointerup"]) p.root.querySelector(".tab")!.dispatchEvent(new FakeEvent(type));
await wait(60);   // the press and its click are over
await show(p, view({ stores: falls(5 * HOUR) }));
assert.ok(!line(p).hidden, "it went under a finger");
clock += 1600;
await show(p, view({ stores: falls(5 * HOUR) }));
assert.ok(line(p).hidden);
assert.equal(scrolledBy, 0);

// what the line says isn't said again under "Stores"; what it doesn't say still is (SC78)
const under = (): string => p.root.querySelector('.head-tile[data-card="stores"] .tile-under')!.textContent;
await show(p, view({ stores: falls(5 * HOUR) }));
assert.ok(under().includes(held.name), "no line, so the tile says it");
clock += 1600;
await show(p, view({ stores: falls(HOUR - 60) }));
assert.ok(!line(p).hidden);
assert.equal(under(), "");

// a tap on it opens that store
await show(p, view({ stores: falls(60) }));
line(p).click();
assert.ok(!p.root.querySelector(".stores-panel")!.hidden);

// what the strip says never changes its height
const css = readFileSync("src/reset/css/phone.css", "utf8");
assert.ok(/\.left > \.strip \{[^}]*position: sticky;[^}]* height: calc\(3 \* 1\.35 \* var\(--t-body\)/.test(css));

// the Book's parts are all in sight, and it ends over the tabs, with what is read scrolling inside it
const book = readFileSync("src/reset/css/book.css", "utf8");
assert.ok(/^ {2}\.bf-parts \{[^}]*flex-wrap: wrap;/m.test(book) && !book.includes("overflow-x"), "no part of the Book is off the edge");
assert.ok(/^ {2}\.bf \{[^}]*height: calc\(100dvh - var\(--bar-h, 0px\)/m.test(book), "the Book ends over the tabs");
assert.ok(/^ {2}\.bf-page \{ flex: 1 1 0;[^}]*overflow-y: auto;/m.test(book) && /^\.chron-all \{[^}]*height: 100%;/m.test(book), "the chronicle has what its head leaves");
