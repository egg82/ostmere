// The town's page is its people (SC1, SC72): a row is a tap from that person's day, wherever they are, and a crew's name from the crew's.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const town = async (name: string, change: (view: Wire["View"]) => Wire["View"] = (v) => v): Promise<Page> => {
  const p = await page([name], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), change); });
  p.root.querySelector('.tab[data-tab="town"]')!.click();
  await wait(5);
  return p;
};
const hard = payload<Wire["Shown"]>("place/hard").view;
const crew = hard.days.find((d) => d.kind === "crew")!, person = hard.days.slice(1).find((d) => d.kind === "person")!;
const them = hard.people.find((x) => x.person === person.owner)!;
assert.ok(them.at_place!.id !== "town", "the case is somebody who is away");

let p = await town("place/hard");
const button = (owner: string): FakeEl => all(p, ".to-person").find((b) => b.dataset["owner"] === owner)!;
const theirs = button(person.owner);
assert.ok(theirs.parent!.className.includes("place-person"), "the day is on the person's own row");
assert.ok(theirs.querySelector(".face"));
assert.equal(theirs.querySelector(".person-at")!.textContent, them.at_place!.name);
assert.equal(all(p, ".person-at").length, hard.days.slice(1).filter((d) => d.kind === "person").length, "only of those who are away");
assert.ok(button(crew.owner).parent!.className.includes("crew-name"), "a crew's is on its name, with nobody of it in sight");

// what is under a finger is the same node after the next view
p.held.take(payload<Wire["Shown"]>("place/hard"));
assert.equal(button(person.owner), theirs);
theirs.click();
assert.ok(p.root.querySelector(".mix-page"));

// one person: nobody to look for and nobody to put first
p = await town("place/hard", (v) => ({ ...v, people: v.people.filter((x) => x.at_place?.id === "town").slice(0, 1) }));
assert.equal(p.root.querySelector(".people-search")!.hidden, true);
assert.deepEqual(all(p, ".pin").map((b) => b.hidden), [true]);

// a card that sends a party is on the town's page, with its board
const sends = hard.cards.find((c) => c.at_place!.id === "town")!;
p = await town("place/hard", (v) => ({ ...v, cards: v.cards.map((c) => (c.card === sends.card ? { ...c, most: 3 } : c)) }));
assert.deepEqual(all(p, ".place-page .card-more").map((b) => b.dataset["card"]), [sends.card]);

// the order of the parts: the people come first on the town's page, what is decided comes first on a place's
const order = (): string[] => all(p, ".place-page > .place-part").filter((s) => !s.hidden).map((s) => s.className.split(" ")[1]!).filter((w) => w === "here" || w === "decided_here" || w === "work_here");
assert.deepEqual(order(), ["here", "decided_here", "work_here"]);
p.root.querySelector('.tab[data-tab="map"]')!.click();
p.root.querySelector('.place-row[data-place="l1"]')!.click();
await wait(10);
assert.deepEqual(order(), ["decided_here", "here", "work_here"]);
