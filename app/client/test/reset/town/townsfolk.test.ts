// The town page's people (SC72): grouped by crew, searched by name, pinned first and kept.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, type Page } from "../page";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const names = (p: Page): string[] => all(p, ".townsfolk .person-name").map((n) => n.textContent);
const view = payload<Wire["Shown"]>("forty_people").view;
const said = (x: { name: string; doing: string | null }): string => x.doing ?? x.name;
const inTown = view.people.filter((x) => x.at_place?.id === "town");
const away = view.people.find((x) => x.at_place?.id !== "town")!;

const stored = new Map<string, string>();
Object.assign(globalThis, { localStorage: { getItem: (k: string) => stored.get(k) ?? null, setItem: (k: string, v: string) => { stored.set(k, v); } } });
const town = async (): Promise<Page> => {
  const p = await page(["forty_people"]);
  all(p, ".tab").find((t) => t.dataset["tab"] === "town")!.click();
  return p;
};
let p = await town();

// everybody in town, each under their crew's name
assert.deepEqual([...names(p)].sort(), inTown.map(said).sort());
const crews = [...new Set(inTown.flatMap((x) => (x.in_crew ? [x.in_crew.name] : [])))];
assert.deepEqual(all(p, ".crew-name").map((n) => n.textContent), crews);

// a search finds somebody who is out of town too, and nobody says so
const search = p.root.querySelector(".people-search")! as FakeEl & { value: string };
const type = (text: string): void => { search.value = text; search.dispatchEvent(new FakeEvent("input")); };
type(away.name.toUpperCase());
assert.deepEqual(names(p), [said(away)]);
type("zzz");
assert.deepEqual(names(p), []);
assert.ok(p.root.querySelector(".townsfolk .nobody"));

// a pin puts them first, in town or not, and is there when the page is opened again
type(away.name);
all(p, ".place-person .person-main")[0]!.click();
p.root.querySelector(".person-pin")!.click();
type("");
assert.equal(names(p)[0], said(away));
p = await town();
assert.equal(names(p)[0], said(away));
all(p, ".place-person .person-main")[0]!.click();
p.root.querySelector(".person-pin")!.click();
assert.ok(!names(p).includes(said(away)));
assert.equal(stored.get("ostmere.reset.pins"), "[]");
