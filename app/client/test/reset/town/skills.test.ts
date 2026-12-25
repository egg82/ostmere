// Each skill's row on the town's page under the stores, its bar, and the way to it from the level a card asks for (SC3, SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { turned } from "../../../src/reset/head/rates";
import { openSheetOf, page, payload, pressed, set, upNote, wait, type Page } from "../page";
import { fakeDocument, type FakeEl } from "../../fake-dom";

const shown = payload<Wire["Shown"]>("thirty_cards");
const ASK = "Painting level 5 · have 4";
const HOUR = 3600;

async function game(change: (view: Wire["View"]) => void): Promise<Page> {
  const made = structuredClone(shown);
  const skill = made.view.skills[0]!;
  Object.assign(skill, { now: { since: made.view.at, value: 250_000, rate: 250, limit: 1_000_000 }, level_from: 0, level_to: 1_000_000, raised_by: ["c00"] });
  const card = made.view.cards.find((c) => c.card === "c01")!;
  Object.assign(card, { changes: [], matters: "need", unmet_need: ASK, blocked: null, unmet_link: { to: "skill", id: skill.skill, words: ASK } });
  change(made.view);
  return page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
}

const fill = (row: FakeEl): string => row.querySelector(".skill-fill")!.style["transform"]!;
const tab = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === id)!;
const rowOf = (p: Page): FakeEl => p.root.querySelector(".skill-row")!;
const asked = (p: Page): FakeEl => openSheetOf(p).querySelector(".sheet-at")!;
const opened = (p: Page): FakeEl => { p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.click(); return asked(p); };

/** How far the clock is ahead. */
let ms = 0;
const real = performance.now.bind(performance);
performance.now = () => real() + ms;

// a row says the level, what the next brings and the cards that raise it, and its bar stands where the clock does
let p = await game(() => undefined);
tab(p, "town").click();
await wait();
assert.equal(p.root.querySelectorAll(".skill-row").length, 1);
const skill = shown.view.skills[0]!, name = shown.view.cards.find((c) => c.card === "c00")!.name;
const said = rowOf(p).textContent;
for (const part of [skill.name, "4", skill.brings!, name]) assert.ok(said.includes(part), `the row doesn't say ${part}: ${said}`);
assert.ok(fill(rowOf(p)).startsWith("scaleX(0.25"), fill(rowOf(p)));
assert.ok(rowOf(p).closest(".skill-list"), "the row is in the list");
{
  const noted = await game((view) => {
    view.notes = [{ line: "sk1", text: "t", beside: { to: "skill", id: view.skills[0]!.skill }, links: [], leads: null }];
    view.questions = [];
  });
  tab(noted, "town").click();
  await wait();
  set(noted, ".skill-row", 10, 100, 300, 60);
  await pressed();
  assert.equal(upNote(), "sk1", "a note has no place by the row");
  assert.ok(rowOf(noted).classList.contains("noted"));
}

// the bar moves with the clock, and reaching the level is what the server is then asked about
const view = structuredClone(shown.view);
Object.assign(view.skills[0]!, { now: { since: view.at, value: 250_000, rate: 250, limit: 1_000_000 }, level_to: 1_000_000 });
assert.equal(turned(view, view.at), false);
assert.equal(turned(view, view.at + HOUR), true);
ms = HOUR * 1000;
tab(p, "work").click();
tab(p, "town").click();
assert.equal(fill(rowOf(p)), "scaleX(1)");

// at the top: the name, the level and the word on one line, with no bar, no cards and nothing about what raises it
const has = (sel: string): boolean => !rowOf(p).querySelector(sel)!.hidden;
p = await game(() => undefined);
tab(p, "town").click();
assert.deepEqual([rowOf(p).classList.contains("at-top"), has(".skill-track"), has(".skill-cards")], [false, true, true]);
p = await game((v) => { Object.assign(v.skills[0]!, { level_to: null, brings: "max" }); });
tab(p, "town").click();
assert.deepEqual([rowOf(p).classList.contains("at-top"), has(".skill-track"), has(".skill-cards")], [true, false, false]);
assert.equal(rowOf(p).textContent.replace(/\s+/g, " ").trim(), `${skill.name} level ${skill.level} max`);

// the level a card asks for goes to the row, and back
ms = 0;
p = await game(() => undefined);
const way = opened(p).querySelectorAll(".way").find((w) => w.textContent === ASK)!;
assert.equal(way.textContent, ASK);
way.click();
await wait();
assert.equal(tab(p, "town").getAttribute("aria-current"), "page");
assert.equal(fakeDocument.activeElement, rowOf(p));
assert.equal(rowOf(p).scrolls.length, 1);
const back = p.root.querySelector(".trail-bar")!;
assert.equal(back.hidden, false);
back.querySelector("button")!.click();
await wait();
assert.equal(tab(p, "work").getAttribute("aria-current"), "page");

// with no town page to go to, it is words alone
p = await game((v) => { v.screens = v.screens.filter((s) => s.screen !== "town"); });
assert.equal(opened(p).querySelectorAll(".way").find((w) => w.textContent === ASK), undefined);
assert.ok(asked(p).textContent.includes(ASK));
performance.now = real;
