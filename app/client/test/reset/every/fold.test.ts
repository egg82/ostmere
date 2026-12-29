// More than eight everyday jobs (769): those with no share fold into one last row, which opens them there.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait } from "../page";
import { at, send, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const JOB: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true };
const MIXES: Wire["Mix"][] = [{ ...base.mixes[0]!, mix: "main", name: "Main", retired: null, parts: [{ kind: "card", card: "x3", share: 2000, name: null, finished: false }] }];
/** `n` jobs: x3 has a share and x5 works by itself. */
const jobs = (n: number): Wire["View"] => at(Array.from({ length: n }, (_, i) => (i === 5 ? { ...JOB, mixable: false } : JOB)),
  { days: [{ ...base.days[0]!, owner: "player", running: "main", active: "main", job: null }], mixes: MIXES });

let view = jobs(10);
const p = await page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => view); });
const block = () => p.root.querySelectorAll(".work-group").find((g) => g.classList.contains("every_day"))!;
const stand = (): string[] => block().querySelectorAll(".work-card").filter((c) => !c.hidden).map((c) => c.querySelector(".card-title")!.textContent);
const more = () => block().querySelector(".jobs-more")!;

assert.deepEqual(stand(), ["card 3", "card 5"]);
assert.equal(more().textContent, "8 more jobs");
assert.equal(block().querySelectorAll(".card-list > li").at(-1)!.querySelector(".jobs-more")!, more());

// one that comes while the player is on the page joins at the end, and folds nothing
send(p, view = jobs(11));
await wait(900);
assert.deepEqual(stand(), ["card 3", "card 5", "card 10"]);

more().click();
assert.deepEqual(stand(), Array.from({ length: 11 }, (_, i) => `card ${i}`));
assert.equal(block().querySelector(".jobs-more"), null);

// one alone is one more job, not one more jobs (797)
const ten = jobs(10), held = Array.from({ length: 10 }, (_, i) => `x${i}`).filter((id) => id !== "x5" && id !== "x7");
view = { ...ten, mixes: [{ ...ten.mixes[0]!, parts: held.map((card) => ({ kind: "card", card, share: 1000, name: null, finished: false })) }] };
const q = await page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => view); });
assert.equal(q.root.querySelector(".jobs-more")!.textContent, "1 more job");
