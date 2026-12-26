// A job with no share in the player's mix: its card asks how much of the day it gets, and a key does it all at once (765).
import assert from "node:assert/strict";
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

const sent: Wire["Action"][] = [], tried: Wire["Action"][] = [];
let view = shown();
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.preview = async ({ trying }) => {
    tried.push(...trying);
    const until = view.at + 86_400;
    return { kind: "preview", until_at: until, whole: true, bar: view.bar, landings: [{ card: "x1", name: "", lands_at: view.at + 7200, short_of: null }], goals: [], rows_full: [], skill_levels: [], mix_names: [], stores_after: [] };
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

await tap(p, "x1");
await wait(600);
assert.equal(sheet(p, "x1").querySelector(".card-ask p")!.textContent, "How much of your day goes into it?");
assert.deepEqual(keys().map((b) => b.querySelector("b")!.textContent), ["10", "25", "33", "50", "75"]);
assert.ok(keys().every((b) => b.getAttribute("aria-pressed") === "false"));
assert.ok(keys()[1]!.querySelector("span")!.textContent.length > 0, "each key says when");
assert.equal(sheet(p, "x1").querySelector(".card-start")!.hidden, true);
assert.equal(sent.length, 0);
assert.equal(tried.filter((a) => a.kind === "start_share").length >= 5, true);

// a redraw with the same actions asks nothing; another count, or the card opened again, asks
const asked = tried.length;
send(p, { ...view });
await wait(600);
assert.equal(tried.length, asked);
send(p, view = { ...view, actions: view.actions + 1 });
await wait(900);
assert.equal(tried.length, asked + 5);
sheet(p, "x1").close();
await tap(p, "x1");
await wait(900);
assert.equal(tried.length, asked + 10);

keys()[1]!.click();
await wait();
assert.deepEqual(sent, [{ kind: "start_share", card: "x1", mix: "main", parts: [CARD("x0", 2000), CARD("x9", 5500), CARD("x1", 2500)] }]);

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
