// A name in the Book's column of faces that doesn't fit gets smaller letters, down to their size at 1, and never breaks
// inside a word. The fake DOM lays nothing out: a name here is as wide as its longest word's letters at its size.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, wait } from "../page";

// every watcher the page makes is told, the column's among them
const watchers: (() => void)[] = [];
const resized = (): void => { for (const tell of watchers) tell(); };
Object.assign(globalThis, { ResizeObserver: class { constructor(tell: () => void) { watchers.push(tell); } observe(): void { /* told by the test */ } disconnect(): void { /* kept */ } } });

const p = await page(["book/visit"], (s) => { s.book = () => Promise.resolve(payload<Wire["BookShown"]>("book/visit_words")); });
const press = async (selector: string): Promise<void> => { p.root.querySelector(selector)!.click(); await wait(80); };
await press('.tab[data-tab="book"]');
await press('.book-part[data-part="people"]');
const names = p.root.querySelectorAll(".book-row .row-title") as (FakeEl & { clientWidth: number; scrollWidth: number })[];
assert.ok(names.length > 0, "no face has a name");
const name = names[0]!, root = fakeDocument.documentElement;

const ROOM = 60, EM = 0.5, META = 13;
let letters = 0;
const size = (): number => parseFloat(name.style["fontSize"] || "") || META * Number(root.style.getPropertyValue("--ts"));
Object.defineProperty(name, "clientWidth", { get: () => ROOM, configurable: true });
Object.defineProperty(name, "scrollWidth", { get: () => Math.max(ROOM, letters * EM * size()), configurable: true });
Object.assign(globalThis, { getComputedStyle: () => ({ get fontSize() { return `${size()}px`; }, bottom: "0px" }) });

for (const ts of [1, 1.2, 1.4]) {
  root.style.setProperty("--ts", String(ts));
  for (letters = 1; letters <= 14; letters++) {
    resized();
    const full = META * ts, needs = ROOM / (letters * EM);
    if (needs >= full) assert.equal(name.style["fontSize"] ?? "", "", `${letters} letters fit at ${ts}`);
    else if (needs >= META) assert.ok(size() <= needs && size() > needs - 0.2, `${letters} letters at ${ts}: ${size()}px`);
    else assert.equal(size(), META, `${letters} letters at ${ts}: not under the size at 1`);
  }
}
root.style.setProperty("--ts", "1");

assert.ok(/^\.row-title \{[^}]*overflow-wrap: normal;/m.test(readFileSync("src/reset/css/book.css", "utf8")), "a name breaks inside a word");
