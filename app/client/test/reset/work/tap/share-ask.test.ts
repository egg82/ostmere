// A job with no share in the player's mix: its card asks how much of the day it gets, and a key does it all at once (765).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, payload, wait } from "../../page";
import { at, row, send, sheet, tap } from "../tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const CARD = (card: string, share: number): Wire["Part"] => ({ kind: "card", card, share, name: null, finished: false });
const MIX = [CARD("x0", 2000), CARD("x9", 6000)];
const day = (owner: string, running: string): Wire["View"]["days"][number] => ({ ...base.days[0]!, owner, running, active: running });
const JOB = { share_ask: true, nobody_on: true, one_tap: null, upside: "up", group: "could_start" } as const;
const shown = (others: string | null = null): Wire["View"] => at([{ upside: "plain" }, JOB, { ...JOB, nobody_on: false }], {
  days: [day("player", "main"), ...(others ? [day(others, "main")] : [])], mixes: [{ ...base.mixes[0]!, mix: "main", name: "Main", parts: MIX, retired: null }],
});

const sent: Wire["Action"][] = [], tried: Wire["Action"][] = [], askings: string[] = [];
let held = Promise.resolve(), answer = (): void => undefined;
const hold = (): void => { held = new Promise((done) => { answer = done; }); };
let view = shown();
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.times = async ({ card, trying }) => {
    askings.push(card);
    tried.push(...trying);
    await held;
    // one share's time can't be told
    return { kind: "times", times: trying.map((_, i) => (i === 3 ? null : { lands_at: view.at + 7200, until_at: view.at + 86_400 })) };
  };
  s.act = async (request) => { sent.push(request.action); return { kind: "view", view } as Wire["Shown"]; };
});
const titles = (): string[] => p.root.querySelectorAll(".work-card .card-title").map((n) => n.textContent);
const keys = () => sheet(p, "x1").querySelectorAll(".card-ask .mt-keys > button").filter((b) => !b.hidden);

// the begun one says that nobody is on it and stands first of what could be started
assert.equal(row(p, "x1").querySelector(".card-upside")!.textContent, "Nobody is working on this");
assert.equal(row(p, "x1").querySelector(".card-upside")!.hidden, false);
assert.equal(titles()[0], "card 1");
assert.ok(row(p, "x1").classList.contains("ready"));

hold();
await tap(p, "x1");
await wait(600);
// the five are asked in one request
assert.deepEqual(askings, ["x1"]);
assert.equal(tried.length, 5);
const whens = (): string[] => keys().map((b) => b.querySelector("span")!.textContent);
assert.deepEqual(whens(), ["", "", "", "", ""]);
// their times come in together, and the one that can't be told has none
answer();
await wait(20);
assert.deepEqual(whens().map((t) => t !== ""), [true, true, true, false, true]);
// the room for them is kept from the start, so nothing moves as they come
assert.ok(/^\.card-ask > \.mt-keys > button > span:not\(\[hidden\]\) \{ display: block; min-height: 1lh;/m.test(readFileSync("src/reset/css/work.css", "utf8")));
assert.ok(keys().every((b) => !b.querySelector("span")!.hidden));
assert.equal(sheet(p, "x1").querySelector(".card-ask p")!.textContent, "How much of your day goes into it?");
assert.deepEqual(keys().map((b) => b.querySelector("b")!.textContent), ["10", "25", "33", "50", "75"]);
assert.ok(keys().every((b) => b.getAttribute("aria-pressed") === "false"));
assert.equal(sheet(p, "x1").querySelector(".card-start")!.hidden, true);
assert.equal(sent.length, 0);
assert.ok(tried.every((a) => a.kind === "start_share"));

// a redraw with the same actions asks nothing; another count, or the card opened again, asks
const asked = tried.length;
send(p, { ...view });
await wait(600);
assert.equal(tried.length, asked);
send(p, view = { ...view, actions: view.actions + 1 });
await wait(900);
assert.equal(tried.length, asked + 5);
sheet(p, "x1").close();
hold();
await tap(p, "x1");
await wait(900);
assert.equal(tried.length, asked + 10);
// and a key works before the answer is there

keys()[1]!.click();
await wait();
assert.deepEqual(sent, [{ kind: "start_share", card: "x1", mix: "main", parts: [CARD("x0", 2000), CARD("x9", 5500), CARD("x1", 2500)] }]);
answer();

// where somebody else runs the same mix, what is sent is a copy (773)
sent.length = 0;
view = shown("crew_1");
send(p, view);
await wait();
await tap(p, "x2");
await wait();
sheet(p, "x2").querySelectorAll(".card-ask .mt-keys > button")[0]!.click();
await wait();
assert.equal(sent.length, 1);
assert.ok(sent[0]!.kind === "start_share" && sent[0]!.mix !== "main" && sent[0]!.parts.length === 3);

// a rule of theirs that has the mix on makes it theirs too
sent.length = 0;
view = { ...shown("crew_1"), actions: view.actions + 1 };
view.days[1] = { ...view.days[1]!, active: null, running: null, rules: [{ kind: "mix", when: { kind: "otherwise" }, and_when: null, mix: "main" }] };
send(p, view);
await wait();
await tap(p, "x1");
await wait();
keys()[0]!.click();
await wait();
assert.ok(sent[0]!.kind === "start_share" && sent[0]!.mix !== "main");
