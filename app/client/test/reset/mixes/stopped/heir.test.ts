// In a mix that has stopped, "Add job" puts in the job that takes the old one's place with the share the old one had, and from then
// on the old one's share is no part of the 100% (903). Taken out before or after, the mix that is saved is the same one.
import assert from "node:assert/strict";
import { dragged, past } from "../../../../src/reset/mixes/shares";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, wait, type Page } from "../../page";
import { button, idle, names, nudge, open, press, shares } from "../editor/helpers";

const base = payload<Wire["Shown"]>("first_day").view;
const [first, second] = base.cards as [Wire["Card"], Wire["Card"]];
const heir = { ...first, card: "z", name: "Better" };
const job = (card: string, name: string, share: number) => ({ kind: "card" as const, card, share, name, finished: false });
const main = { mix: "m", name: "Main", retired: { id: "a", name: "Old", heir: { id: "z", name: "Better" } },
  parts: [job("a", "Old", 5500), job(second.card, second.name, 4500)] };

let now = 0;
const up = async (mix: Wire["View"]["mixes"][number] = main): Promise<Page> => {
  const p = await page(["first_day"], (server) => {
    const got = payload<Wire["Shown"]>("first_day");
    server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes: [mix], days: [{ ...got.view.days[0]!, active: "m", running: "m" }], cards: [first, second, heir] } });
  }, () => now);
  press(p.root.querySelector(".th-edit")!);
  return p;
};
const add = (p: Page, card: string): void => {
  if (p.root.querySelector(".mt-offer")!.hidden) press(p.root.querySelector(".mt-add")!);
  press(p.root.querySelectorAll(".mix-tile").find((t) => t.dataset["part"] === `card:${card}`)!);
};
const takeOut = (p: Page, name: string): void => { now += 1500; press(button({ ...p, root: open(p, names(p).indexOf(name)) }, "Take out")); };
const saves = (p: Page): boolean => !p.root.querySelector(".mt-foot .main-button")!.hidden;
const read = (p: Page): unknown[] => [names(p), shares(p), idle(p)];
const sent = async (p: Page): Promise<unknown> => {
  press(p.root.querySelector(".mt-foot .main-button")!);
  await wait(20);
  const action = p.server.asked[0]!.action;
  return action.kind === "save_mix" && action.parts.map((part) => (part.kind === "card" ? [part.card, part.share] : []));
};
const SAVED = [[second.card, 4500], ["z", 5500]];
const AFTER = [[second.name, "Better"], ["45%", "55%"], null];

// added first: 55 beside 55, what counts is 100 and nothing is idle, and Save waits for the old one to be out
let p = await up();
add(p, "z");
assert.deepEqual(read(p), [["Old", second.name, "Better"], ["55%", "45%", "55%"], null]);
assert.equal(saves(p), false);
takeOut(p, "Old");
assert.deepEqual(read(p), AFTER);
assert.deepEqual(await sent(p), SAVED);

// taken out first: the one that takes its place still comes with its share
p = await up();
takeOut(p, "Old");
assert.equal(idle(p), "55%");
add(p, "z");
assert.deepEqual(read(p), AFTER);
assert.deepEqual(await sent(p), SAVED);

// the player changes the number: the others give, the old one doesn't count and keeps what it says
p = await up();
add(p, "z");
nudge(p, 2, "more");
assert.deepEqual(read(p), [["Old", second.name, "Better"], ["55%", "40%", "60%"], null]);
nudge(p, 2, "less");
nudge(p, 2, "less");
assert.deepEqual(read(p), [["Old", second.name, "Better"], ["55%", "40%", "50%"], "10%"]);

// idle time that the mix had is used first, and any other job comes in as today: an equal part, from every job that is in
p = await up({ ...main, parts: [job("a", "Old", 5000), job(second.card, second.name, 3000)] });
add(p, "z");
assert.deepEqual(read(p), [["Old", second.name, "Better"], ["50%", "30%", "50%"], "20%"]);
p = await up();
add(p, first.card);
assert.deepEqual(shares(p), ["37%", "30%", "33%"]);

// on a wide page the job aside has its grip at the bar's start where it stands first, and a drag of it moves nothing
const parts = main.parts.concat(job("z", "Better", 5500));
assert.deepEqual(past(parts, { kind: "card", id: "a" }, (rest) => dragged(rest, -1, 3000)), parts);
