// The everyday jobs on Tasks (769): a last group under its heading, each tile with its share of the day, the keys of a share on
// a tap and "Take out" apart, and no number on the tab.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { newCards } from "../../../src/reset/work/work";
import { changed, page, payload, wait } from "../page";
import { at, row, sheet, tap, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const JOB: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true, tap_takes: 45 };
const hourly = (price: Card["price"]): Card["hour"] => ({ price, makes: [] });
const part = (card: string, share: number): Wire["Part"] => ({ kind: "card", card, share, name: null, finished: false });
const MIXES: Wire["Mix"][] = [
  { ...base.mixes[0]!, mix: "main", name: "Main", retired: null, parts: [part("x1", 2000), { kind: "mix", mix: "in", share: 5000 }] },
  { ...base.mixes[0]!, mix: "in", name: "In", retired: null, parts: [part("x2", 5000)] },
];
const view: Wire["View"] = at([
  { upside: "plain" },
  { ...JOB, hour: hourly([]) },
  { ...JOB, hour: hourly([]) },
  { ...JOB, changes: ["first_shown"] },
  { ...JOB, mixable: false, queue_as: "load", one_tap: "start", tap_takes: 1800 },
  { ...JOB, hour: null, price: [{ store: "s", name: "stones", one: null, need_units: 3_600_000, have_units: 0, laid_units: 0, gathering: null }] },
  { group: null, at_place: { id: "town", name: "Town" } },
], { days: [{ ...base.days[0]!, owner: "player", running: "main", active: "main", job: null }], mixes: MIXES });

const sent: Wire["Action"][] = [];
let now = 0;
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.act = async (request) => { sent.push(request.action); return { kind: "view", view } as Wire["Shown"]; };
}, () => now);
const foot = (id: string): string => row(p, id).querySelector(".card-foot")!.textContent;
const keys = (id: string) => sheet(p, id).querySelectorAll(".card-ask .mt-keys > button").filter((b) => !b.hidden);
const said = (id: string): string[] => keys(id).map((b) => b.querySelector("b")!.textContent);

const groups = p.root.querySelectorAll(".work-group").filter((g) => !g.hidden);
assert.equal(groups.at(-1)!.querySelector(".group-title")!.textContent.trim(), "Every day");
assert.deepEqual(groups.at(-1)!.querySelectorAll(".card-title").map((n) => n.textContent), ["card 1", "card 2", "card 4", "card 5"]);
// the new one stands on top, the same tile, until it has been used (SC24)
assert.deepEqual(groups[0]!.querySelectorAll(".card-title").map((n) => n.textContent), ["card 3"]);
assert.deepEqual(["x1", "x2", "x3", "x4"].map(foot), ["45s", "45s", "45s", "30m"]);
assert.ok(["x1", "x2", "x3", "x4"].every((id) => row(p, id).classList.contains("every-day") && !row(p, id).classList.contains("unready")));
assert.ok(row(p, "x5").classList.contains("unready"), "a store short");
assert.ok(row(p, "x5").querySelector(".card-needs")!.textContent.includes("stones"));
assert.equal(newCards(view), 0);
assert.equal(p.root.querySelector(".standing")!.hidden, true);

await tap(p, "x1");
await wait(600);
assert.equal(sheet(p, "x1").querySelector(".card-ask p")!.textContent, "How much of your day goes into it?");
assert.deepEqual(said("x1"), ["10", "25", "33", "50", "75", "Take out"]);
assert.deepEqual(keys("x1").map((b) => b.getAttribute("aria-pressed")), ["false", "false", "false", "false", "false", "false"]);
keys("x1")[1]!.click();
await wait();
assert.deepEqual(sent.at(-1), { kind: "start_share", card: "x1", mix: "main", parts: [part("x1", 2500), { kind: "mix", mix: "in", share: 5000 }] });

await tap(p, "x2");
await wait(600);
assert.equal(keys("x2")[1]!.getAttribute("aria-pressed"), "true");
sheet(p, "x2").close();

await tap(p, "x1");
await wait(600);
keys("x1").at(-1)!.click();
await wait();
assert.deepEqual(sent.at(-1), { kind: "start_share", card: "x1", mix: "main", parts: [{ kind: "mix", mix: "in", share: 5000 }] });

// pressed again at once, here or on another card, it sends nothing (791); another key answers
const taken = sent.length;
await tap(p, "x2");
await wait(600);
keys("x2").at(-1)!.click();
await wait();
assert.equal(sent.length, taken);
keys("x2")[0]!.click();
await wait();
assert.equal(sent.length, taken + 1);
await tap(p, "x2");
await wait(600);
now += 1500;
keys("x2").at(-1)!.click();
await wait();
assert.equal(sent.length, taken + 2);

// one that isn't in the mix has nothing to take out
await tap(p, "x3");
await wait(600);
assert.deepEqual(said("x3"), ["10", "25", "33", "50", "75"]);
sheet(p, "x3").close();

// one that is laid a load at a time opens with no question
await tap(p, "x4", ".card-more");
await wait(600);
assert.equal(sheet(p, "x4").querySelector(".card-ask")!.hidden, true);
