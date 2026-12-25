// A place's picture: dragged about from its focus (SC61), a tap telling who is there (SC60), and a drawing that is missing.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fixtureArt } from "../../../fixtures/reset-art";
import { Pictured } from "../../../src/reset/scene/picture";
import { under } from "../../../src/reset/places/looking";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, type Page } from "../page";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => p.root.querySelector(sel)!;
const view = payload<Wire["Shown"]>("forty_people").view;
const seen = view.picture!;
const figures = seen.figures;
const pair = figures.slice(0, 3);   // 22 art pixels apart, side by side

// who is under a point: two who stand close are both found, one further off isn't
assert.deepEqual(under(pair, 1, { x: figures[0]!.x + 11, y: figures[0]!.y - 20 }).map((f) => f.person), ["p00", "p01"]);
assert.deepEqual(under(pair, 2, { x: figures[0]!.x * 2, y: figures[0]!.y * 2 - 20 }).map((f) => f.person), ["p00"]);
assert.deepEqual(under(pair, 1, { x: figures[0]!.x, y: figures[0]!.y + 5 }), []);

const p = await page(["forty_people"]);
const everybody = figures.map((f) => f.person);
assert.deepEqual(p.server.met, [], "nobody is met by a picture that isn't on screen");
all(p, ".tab").find((t) => t.dataset["tab"] === "town")!.click();
assert.deepEqual(p.server.met, everybody);

// a button for each, named, in the order they are drawn
const buttons = all(p, ".figure-tap");
const drawn = [...figures].sort((a, b) => a.y - b.y || a.x - b.x);
assert.deepEqual(buttons.map((b) => b.getAttribute("aria-label")), drawn.map((f) => f.name));

// laid out on a phone: as wide a part of it as today's page fits (768), and scrolled to where something is happening
const box = one(p, ".looking-box");
const scrolled = box as FakeEl & { scrollLeft: number; scrollTop: number };
const art = one(p, ".looking-art");
const size = (w: number, h: number): void => { Object.assign(box, { clientWidth: w, clientHeight: h }); };
size(360, 222);
const focus = seen.focus ?? { x: seen.width / 2, y: seen.height / 2 };
const again = async (): Promise<void> => { all(p, ".tab").find((t) => t.dataset["tab"] === "work")!.click(); all(p, ".tab").find((t) => t.dataset["tab"] === "town")!.click(); };
await again();
const scale = 360 / 768;
assert.equal(art.style["width"], `${seen.width * scale}px`);
assert.equal(scrolled.scrollLeft, focus.x * scale - 180);
assert.equal(scrolled.scrollTop, focus.y * scale - 111);
assert.deepEqual(p.server.met, everybody, "each is told once");
// where the player dragged to is kept
Object.assign(box, { scrollLeft: 400, scrollTop: 90 });
box.dispatchEvent(new FakeEvent("scroll"));
await again();
assert.equal(scrolled.scrollLeft, 400);

// a key on one button says that one: what they're doing and why they can't be sent
const card = one(p, ".who-card");
assert.equal(card.hidden, true);
all(p, ".figure-tap").find((b) => b.dataset["person"] === "p01")!.click();
const bertrand = view.people.find((x) => x.person === "p01")!;
assert.equal(card.hidden, false);
assert.ok(bertrand.doing !== null && bertrand.doing.includes(bertrand.name));
assert.deepEqual(all(p, ".who-card .person-name").map((n) => n.textContent), [bertrand.doing], "the sentence stands in place of the name");
assert.equal(card.querySelector(".person-kept")!.textContent, bertrand.kept);
one(p, ".who-close").click();
assert.equal(card.hidden, true);

// a finger between two who stand close says both
const two = all(p, ".figure-tap").find((b) => b.dataset["person"] === "p01")!;
two.dispatchEvent(new FakeEvent("click", { detail: 1, clientX: figures[0]!.x * scale + 5, clientY: figures[0]!.y * scale - 20 }));
const said = all(p, ".who-card .person-name").map((n) => n.textContent);
assert.deepEqual(said, under(figures, scale, { x: figures[0]!.x * scale + 5, y: figures[0]!.y * scale - 20 })
  .map((f) => view.people.find((x) => x.person === f.person)?.doing ?? f.name));
assert.equal(view.people.find((x) => x.person === figures[0]!.person)!.doing, null, "one who is on no card goes by the name alone");
assert.ok(said.includes(figures[0]!.name));

const come = structuredClone(p.held.latest!) as Wire["Shown"];
come.view.picture!.figures.push({ ...figures[0]!, person: "newcomer" });
p.held.take(come);
assert.deepEqual(p.server.met, [...everybody, "newcomer"], "who comes while it is on screen is told, and alone");

// on a wide page there is nothing to look round for: a later town is all in its box, and a mouse drags nothing
Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => {} }) });
const later = structuredClone(come);
Object.assign(later.view.picture!, { width: 832, height: 448, drawing: `${seen.drawing}-later` });
size(590, 288);
p.held.take(later);
assert.equal(art.style["height"], "288px");
assert.equal(box.style["maxWidth"], `${832 * (288 / 448)}px`);
assert.equal(box.dataset["whole"], "true");
Object.assign(box, { scrollLeft: 0, scrollTop: 0 });
box.dispatchEvent(new FakeEvent("pointerdown", { pointerType: "mouse", button: 0, clientX: 100, clientY: 100 }));
box.dispatchEvent(new FakeEvent("pointermove", { pointerType: "mouse", clientX: 60, clientY: 60 }));
assert.deepEqual([scrolled.scrollLeft, scrolled.scrollTop], [0, 0]);
box.dispatchEvent(new FakeEvent("pointerup", { pointerType: "mouse", button: 0 }));
size(500, 288);   // narrower than it is high enough for: the width holds it
p.held.take(structuredClone(later));
assert.equal(art.style["width"], "500px");

// missing drawings: a person stands as their initial, a piece and the ground are left out; a toned one is marked
fakeDocument.body.replaceChildren();
const picture = new Pictured(fixtureArt);
const toned = { ...seen, figures: [{ ...figures[0]!, toned: true }, figures[1]!] };
picture.draw(toned, null);
document.body.append(picture.node);
const node = fakeDocument.body;
assert.deepEqual(node.querySelectorAll("img.stood").map((i) => i.classList.contains("toned")).filter(Boolean), [true]);
for (const img of node.querySelectorAll("img")) img.dispatchEvent(new FakeEvent("error"));
assert.equal(node.querySelectorAll("img").length, 0);
assert.deepEqual(node.querySelectorAll(".unseen").map((n) => n.textContent), [figures[0]!.name[0], figures[1]!.name[0]]);
