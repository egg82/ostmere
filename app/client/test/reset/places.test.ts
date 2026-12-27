// The four tabs, each once its record opens it (SC3), one page for every place (SC32), a finished one (SC33) and a first showing.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { changed, page, payload, wait, type Page } from "./page";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const tabs = (p: Page): string[] => all(p, ".tab[data-tab]").filter((t) => !t.hidden).map((t) => t.dataset["tab"]!);
const tab = (p: Page, id: string): FakeEl => all(p, ".tab[data-tab]").find((t) => t.dataset["tab"] === id)!;
const row = (p: Page, id: string): FakeEl => all(p, ".place-row").find((r) => r.dataset["place"] === id)!;
const part = (p: Page, name: string): FakeEl => p.root.querySelector(`.place-part.${name}`)!;
const open = async (id: string): Promise<void> => { row(p, id).click(); await wait(10); };
const back = async (): Promise<void> => { p.root.querySelector(".visit-page > .foot-bar > button")!.click(); await wait(10); };
const hard = payload<Wire["Shown"]>("place/hard").view;
const here = (id: string): string[] => hard.people.filter((x) => x.at_place?.id === id).map((x) => x.doing ?? x.name);

// one tab to begin with: nothing that isn't opened is offered; without a rail the bar is drawn all the same, since "More" is its last cell
let p = await page(["place/early"]);
assert.deepEqual(tabs(p), ["work"]);
assert.equal(p.root.querySelector(".tabs")!.hidden, false);
assert.ok(p.root.querySelector(".tabs > .sm-more"), "no More beside the one tab");

// each tab is there once its record holds, its first showing marked until it is opened, and the server told once
p = await page(["place/hard"]);
assert.deepEqual(tabs(p), ["work", "town", "map", "book"]);
assert.equal(tab(p, "map").textContent, "MapNew");
assert.deepEqual(p.server.looked, []);
tab(p, "map").click();
assert.equal(tab(p, "map").textContent, "Map");
assert.ok(p.server.looked.includes("map"));
tab(p, "town").click();
tab(p, "map").click();
assert.equal(p.server.looked.filter((x) => x === "map").length, 1);

// the town's page: who is there or has a day to set, every place's stores and what can still be changed. Its cards are on the work page
tab(p, "town").click();
assert.deepEqual(all(p, ".person-name").map((n) => n.textContent).sort(),
  [...hard.people.filter((x) => x.at_place?.id === "town").map((x) => x.name), ...hard.people.filter((x) => x.at_place?.id !== "town" && hard.days.some((d) => d.owner === x.person)).map((x) => x.name)].sort());
assert.deepEqual(all(p, ".place-page .store-name").map((n) => n.textContent).sort(),
  hard.stores.map((s) => s.name).sort());
assert.ok(hard.stores.some((s) => s.new && p.server.looked.includes(s.store)), "the New one was seen on the visit before");
assert.ok(hard.cards.some((c) => c.at_place!.id === "town" && c.most === 0));
assert.equal(all(p, ".place-page .work-card").length, hard.cards.filter((c) => c.at_place!.id === "town" && c.most > 0).length);
assert.equal(all(p, ".decided_here .changeable").length, 1);
assert.deepEqual(all(p, ".to-person").map((n) => n.dataset["owner"]), hard.days.slice(1).filter((d) => d.kind !== "person").map((d) => d.owner));

// the map's tab: every place and no page under them; a row opens the place's page over the tabs, and Back is the map as it was.
// The town's page hasn't been up, so a place's new store is new on its own page
p = await page(["place/hard"]);
tab(p, "map").click();
// those that are finished stand under the rest, so their whole line breaks no row of the others
assert.deepEqual(all(p, ".place-row").map((r) => r.dataset["place"]), [false, true].flatMap((done) => hard.places.filter((x) => (x.became !== null) === done).map((x) => x.place)));
assert.equal(row(p, "l1").querySelector(".news")!.textContent, "New");
assert.equal(p.root.querySelector(".places-tab .place-page"), null);
await open("l1");
assert.ok(p.server.looked.includes("l1"));
assert.ok(p.root.querySelector(".visit-page .screen-title")!.textContent.startsWith("The mill at Farthing Bottom"));
assert.equal(part(p, "way_there").querySelector("p")!.textContent, "The bridge road, by cart.");
assert.deepEqual(all(p, ".person-name").map((n) => n.textContent), here("l1"));
assert.equal(all(p, ".place-counts li").length, 1);
assert.equal(all(p, ".place-page .store-row").length, hard.stores.filter((s) => s.at_place?.id === "l1").length);
// a new store's mark stays while the page is up and is gone when the player comes back to it: the server was told once
const newHere = hard.stores.filter((s) => s.at_place?.id === "l1" && s.new).map((s) => s.store);
const marked = (): string[] => all(p, ".place-page .store-row").filter((r) => r.querySelector(".news")).map((r) => r.dataset["store"]!);
assert.deepEqual(marked(), newHere);
assert.ok(newHere.length > 0);
await back();
assert.equal(tab(p, "map").getAttribute("aria-current"), "page");
assert.equal(row(p, "l1").querySelector(".news"), null);
await open("l1");
assert.equal(all(p, ".place-page .store-row").length, hard.stores.filter((s) => s.at_place?.id === "l1").length);
assert.deepEqual(marked(), []);
for (const s of newHere) assert.equal(p.server.looked.filter((x) => x === s).length, 1, s);
assert.deepEqual(all(p, ".place-page .card-more").map((h) => h.dataset["card"]), ["c02", "c03", "c04"]);
assert.equal(part(p, "decided_here").querySelectorAll(".changeable").length, 1);
assert.equal(all(p, ".place-person .changeable").length, 1, "a person's answer is by the person");

await back();

// a finished place is one line in the list, and its page keeps what happened there
const finished = hard.places.find((x) => x.became !== null)!;
assert.equal(row(p, "l3").querySelector(".place-became")!.textContent, finished.became);
assert.deepEqual(["l1", "l3"].map((id) => row(p, id).classList.contains("finished")), [false, true]);
await open("l3");
assert.deepEqual(part(p, "past_here").querySelectorAll("p").map((n) => n.textContent), finished.past);
assert.equal(part(p, "here").hidden, true);

// the place the player was last at is marked in the list when they come back to the map
await back();
tab(p, "work").click();
tab(p, "map").click();
assert.equal(row(p, "l3").getAttribute("aria-current"), "true");

// a store's first showing marks the tile until the stores are opened
p = await page(["place/hard"]);
const stores = (): FakeEl => all(p, ".head-tile").find((t) => t.dataset["card"] === "stores")!;
const opened = hard.stores.filter((s) => s.new).map((s) => s.store);
assert.ok(opened.length > 0 && stores().querySelector(".news"));
stores().click();
await wait();
assert.equal(stores().querySelector(".news"), null);
assert.deepEqual(p.server.looked.filter((x) => opened.includes(x)), opened);

// a card looked at on a place's page leaves the count on Tasks then, though no other view has come
p = await page(["place/hard"], (server) => {
  const first = server.open;
  server.open = async () => changed(await first(), (v) => ({ ...v, cards: v.cards.map((c) => (c.card === "c02" ? { ...c, changes: ["new"] as const } : c)) }) as Wire["View"]);
});
const count = (): string => tab(p, "work").textContent;
assert.equal(count(), "Tasks2 New", "the card and the newest question");
tab(p, "map").click();
await open("l1");
all(p, ".place-page .card-more").find((h) => h.dataset["card"] === "c02")!.click();
assert.deepEqual(p.server.looked.filter((x) => x === "c02"), ["c02"]);
await back();
assert.equal(count(), "Tasks1 New");
