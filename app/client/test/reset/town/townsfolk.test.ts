// The town page's people (SC72): searched by name, and a pin that is kept.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, payload, type Page } from "../page";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const names = (p: Page): string[] => all(p, ".townsfolk .person-name").map((n) => n.textContent);
const view = payload<Wire["Shown"]>("forty_people").view;
const away = view.people.find((x) => x.at_place?.id !== "town")!;

const stored = new Map<string, string>();
Object.assign(globalThis, { localStorage: { getItem: (k: string) => stored.get(k) ?? null, setItem: (k: string, v: string) => { stored.set(k, v); } } });
const town = async (): Promise<Page> => {
  const p = await page(["forty_people"]);
  all(p, ".tab").find((t) => t.dataset["tab"] === "town")!.click();
  return p;
};
let p = await town();

// a search finds somebody who is out of town too, and nobody says so
const search = p.root.querySelector(".people-search")! as FakeEl & { value: string };
const type = (text: string): void => { search.value = text; search.dispatchEvent(new FakeEvent("input")); };
type(away.name.toUpperCase());
assert.deepEqual(names(p), [away.name]);
type("zzz");
assert.deepEqual(names(p), []);
assert.ok(p.root.querySelector(".townsfolk .nobody"));

// a pin keeps them on the page, in town or not, and is there when the page is opened again
type(away.name);
all(p, ".town-tile .person-main")[0]!.click();
p.root.querySelector(".person-pin")!.click();
p.root.querySelector('.tab[data-tab="town"]')!.click();
type("");
assert.ok(names(p).includes(away.name));
p = await town();
assert.ok(names(p).includes(away.name));
all(p, ".town-tile .person-main").find((b) => b.dataset["person"] === away.person)!.click();
p.root.querySelector(".person-pin")!.click();
p.root.querySelector('.tab[data-tab="town"]')!.click();
assert.ok(!names(p).includes(away.name));
assert.equal(stored.get("ostmere.reset.pins"), "[]");

// whoever has no work for now has a greyed tile there, pinned or not, with why under the name and no dot (1159)
p = await page(["forty_people"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => ({ ...v, people: v.people.map((x) => (x.person === away.person ? { ...x, no_work: true } : x)) }));
});
p.root.querySelector('.tab[data-tab="town"]')!.click();
const [tile, ...others] = all(p, ".town-tile .greyed");
assert.deepEqual([tile!.dataset["person"], tile!.querySelector(".person-idle")!.textContent, others.length], [away.person, away.kept, 0]);
assert.equal(tile!.querySelector(".idle-mark"), null);
