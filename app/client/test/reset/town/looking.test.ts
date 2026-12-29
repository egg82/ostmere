// A place's picture: dragged about from its focus (SC61), a tap telling who is there (SC60), and a drawing that is missing.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fixtureArt } from "../../../fixtures/reset-art";
import { Pictured } from "../../../src/reset/scene/picture";
import { nearest } from "../../../src/reset/places/looking";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, type Page } from "../page";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => p.root.querySelector(sel)!;
const view = payload<Wire["Shown"]>("forty_people").view;
const seen = view.picture!;
const figures = seen.figures;
const pair = figures.slice(0, 3);   // 22 art pixels apart, side by side

// whose a press is: the one whose middle is nearest of those within reach. A figure is 56 tall here and 44 wide, its feet at its foot.
const whose = (x: number, y: number, finger: boolean, scale = 1): string | null => nearest(pair, scale, { x, y }, finger)?.person ?? null;
const [first, second] = [figures[0]!, figures[1]!];
assert.equal(whose(first.x + 10, first.y - 20, false), "p00");
assert.equal(whose(first.x + 12, first.y - 20, false), "p01", "the nearer, though the one behind is under the point too");
assert.equal(whose(first.x - 30, first.y - 28, false), null, "a mouse reaches the figure itself");
assert.equal(whose(first.x - 30, first.y - 28, true), "p00", "a finger reaches 22 px round");
assert.equal(whose(first.x - 45, first.y - 28, true), null);
assert.equal(whose(first.x, first.y + 20, true), "p00");
assert.equal(whose(first.x, first.y + 20, false), null);
assert.equal(whose(second.x * 2, second.y * 2 - 20, true, 2), "p01", "in the picture's own scale");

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

// a press goes to the one whose middle is nearest, whichever button is on top; a mouse over the picture names them the same way
const top = all(p, ".figure-tap").find((b) => b.dataset["person"] === "p00")!;
const at = { detail: 1, clientX: first.x * scale + 8, clientY: first.y * scale - 20 };
assert.equal(nearest(figures, scale, { x: at.clientX, y: at.clientY }, false)!.person, "p01");
top.dispatchEvent(new FakeEvent("click", at));
assert.deepEqual(all(p, ".who-card .person-name").map((n) => n.textContent),
  [view.people.find((x) => x.person === "p01")!.doing], "one is told, and it is the nearer");
art.dispatchEvent(new FakeEvent("pointermove", { pointerType: "mouse", ...at }));
assert.equal(art.getAttribute("title"), second.name);
art.dispatchEvent(new FakeEvent("pointermove", { pointerType: "mouse", clientX: 4000, clientY: 4000 }));
assert.equal(art.getAttribute("title"), null);
// a finger beside a figure, on no button, still reaches it
one(p, ".who-close").click();
art.dispatchEvent(new FakeEvent("pointerdown", { pointerType: "touch", button: 0 }));
art.dispatchEvent(new FakeEvent("pointerup", { pointerType: "touch", button: 0 }));
art.dispatchEvent(new FakeEvent("click", { detail: 1, clientX: first.x * scale - 30, clientY: first.y * scale - 10 }));
assert.equal(card.hidden, false);
assert.equal(all(p, ".who-card .person-name").length, 1);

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
