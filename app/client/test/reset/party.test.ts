// Sending people (SC27 to SC29), a card's settings (SC30) and how a job ended (SC31), on the payloads of fixtures/reset/sending.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { openSheetOf, page, payload, wait, type Page } from "./page";

const card = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!.closest(".work-card")!;
const open = async (p: Page, id: string): Promise<FakeEl> => { const c = card(p, id); c.querySelector(".card-more")!.click(); await wait(); return openSheetOf(p); };
const send = (c: FakeEl): FakeEl => c.querySelector(".party-foot")!.querySelector(".main-button")!;
const note = (c: FakeEl): string => c.querySelector(".party-note")!.textContent;
const person = (c: FakeEl, id: string): FakeEl => c.querySelectorAll(".candidate").find((b) => b.dataset["person"] === id)!;
const figures = (c: FakeEl): string[] => c.querySelectorAll(".outcome-n").map((n) => n.textContent);
const off = (b: FakeEl): boolean => b.getAttribute("aria-disabled") === "true";

// everybody is listed, whoever can't go with the reason; the usual party is picked, and one tap on the open card sends it
let p = await page(["sending/board", "sending/sent"]);
let c = await open(p, "c20");
assert.equal(c.querySelectorAll(".candidate").length, 40);
assert.equal(c.querySelectorAll(".why-kept").length, 13);
assert.equal(c.querySelector(".party-size")!.textContent, "At least 2, at most 4");
assert.equal(c.querySelector(".party-empty")!.textContent, "If you send nobody, Orla Attercliffe, Sunniva Attercliffe, and Pim Attercliffe will go.");
assert.deepEqual(figures(c), ["62%", "37%", "1%"]);
assert.equal(c.querySelectorAll(".with-them").length, 24, "each other name that could go has its odds");
person(c, "p01").click();
assert.equal(person(c, "p01").getAttribute("aria-pressed"), "false", "somebody who can't go isn't picked");
send(c).click();
await wait();
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "send", card: "c20", person_ids: ["p00", "p02", "p03"] }]);
assert.equal(openSheetOf(p).querySelector(".party-board")!.hidden, true);

// over and under its size, nobody picked, one person only, and odds that nobody knows
p = await page(["sending/board"]);
c = await open(p, "c24");
assert.deepEqual([note(c), off(send(c))], ["No room for more: 3 / 2", true]);
c = await open(p, "c25");
assert.deepEqual([note(c), off(send(c))], ["1 more needed", true]);
c = await open(p, "c26");
assert.deepEqual([note(c), off(send(c)), figures(c)], ["Nobody picked yet", true, ["\u2013", "\u2013", "\u2013"]]);
c = await open(p, "c21");
person(c, "p05").click();
await wait();
assert.equal(send(c).textContent, "Send Tobiah Attercliffe");
c = await open(p, "c22");
assert.equal(c.querySelector(".outcomes")!.textContent, "Nobody knows the chances.");
assert.equal(c.querySelectorAll(".with-them").length, 0);

// odds are for the party as it is picked: none while they are asked for, and a late answer to an older party is dropped
const held: (() => void)[] = [];
p = await page(["sending/board"], (s) => {
  const party = s.party;
  s.party = (r) => new Promise((done) => { held.push(() => { void party(r).then((got) => done(got.kind === "party" ? { ...got, party: { ...got.party, trip: r.person_ids.length * 86_400 * 3 } } : got)); }); });
});
c = await open(p, "c20");
person(c, "p05").click();
person(c, "p05").click();
person(c, "p06").click();
assert.deepEqual([figures(c), off(send(c)), c.querySelectorAll(".with-them").length], [["\u2013", "\u2013", "\u2013"], true, 0]);
held[2]!();
await wait();
const newest = figures(c);
assert.ok(newest.every((f) => f.endsWith("%")));
held[0]!();
held[1]!();
await wait();
assert.deepEqual(figures(c), newest);
assert.equal(c.querySelector(".party-trip")!.textContent.includes("12 days"), true, "an older party's answer was drawn");

// no answer about the odds, then a refused Send: said there, and the pick stands
let down = true;
p = await page(["sending/board", "refused/left_out"], (s) => { const party = s.party; s.party = (r) => (down ? Promise.reject(new Error("offline")) : party(r)); });
c = await open(p, "c21");
assert.deepEqual([send(c).textContent, off(send(c)), figures(c).length], ["Try again", false, 0]);
down = false;
send(c).click();
await wait();
assert.equal(p.server.asked.length, 0, "asking for the odds again sends nobody");
send(c).click();
await wait();
assert.equal(c.querySelector(".party-foot")!.querySelector(".refused")!.textContent, "Bertrand Attercliffe: In bed until Thursday.");
assert.equal(person(c, "p02").getAttribute("aria-pressed"), "true");

// refused for somebody who has been hurt since: the reply has no days, so the line takes them from the party asked about next
let laid = false;
p = await page(["sending/board"], (s) => {
  const party = s.party;
  s.act = () => { laid = true; return Promise.resolve({ kind: "refused", why: "hurt", blocked: null, cannot_go: [{ person: "p02", name: "Sunniva Attercliffe", because: "That can't be done now." }], view: null }); };
  s.party = async (r) => {
    const got = await party(r);
    return laid && got.kind === "party" ? { ...got, party: { ...got.party, hurts: [{ person: "p02", name: "Sunniva Attercliffe", bed_until: 100 * 365 * 86_400, work_until: 0 }] } } : got;
  };
});
c = await open(p, "c21");
send(c).click();
await wait(20);
assert.ok(/^Sunniva Attercliffe: Hurt, up in [^.]+\.$/.test(c.querySelector(".party-foot")!.querySelector(".refused")!.textContent));

// settings: what each choice changes, one tap, the place on its row
p = await page(["sending/settings", "sending/changed"]);
c = await open(p, "c27");
assert.equal(c.querySelectorAll(".choice-effect").length, 5);
assert.deepEqual(c.querySelectorAll(".counts-from").map((n) => n.textContent), ["From the next coat.", "From the next door."]);
c.querySelectorAll(".choice")[1]!.click();
await wait();
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "change_setting", card: "c27", setting: "v1", option: "fast" }]);
assert.deepEqual(c.querySelectorAll(".choice").slice(0, 2).map((b) => b.getAttribute("aria-pressed")), ["false", "true"]);
c = await open(p, "c28");
assert.deepEqual(c.querySelectorAll(".setting-row").map((r) => r.querySelector(".setting-place")!.textContent), ["Lower Example", "The mill at Farthing Bottom", "The quay", "Cooper's Lane"]);
assert.equal(c.querySelectorAll(".effects").length, 1);

// how a job ended: on its card while that is closed, and on a row of its own when the card has gone
p = await page(["sending/ended_hurt"]);
assert.deepEqual(card(p, "c20").querySelectorAll(".hurt-until").map((n) => n.textContent), ["Hurt, up in 2 days", "Hurt, up in 5 days"]);
assert.equal(card(p, "c20").querySelector(".ended-as")!.textContent, "The ladder goes");
p = await page(["sending/ended_well"]);
assert.deepEqual(p.root.querySelectorAll(".gone-name").map((n) => n.textContent), ["Wash the brushes"]);
const silent = payload<Wire["Shown"]>("sending/ended_well");
silent.view.ended = silent.view.ended.map((e) => ({ ...e, result: null, lines: [], hurts: [] }));
p = await page([], (server) => { server.open = () => Promise.resolve(silent); });
assert.equal(p.root.querySelectorAll(".gone-name, .ended").length, 0, "nothing is told, so there is no box");

// a part of the foot that runs past what it shows says so, and after a Send that wasn't done the button is brought back on screen
for (const then of [["refused/left_out"], []]) {
  p = await page(["sending/board", ...then], (s) => { if (then.length === 0) s.act = () => Promise.reject(new Error("offline")); });
  c = await open(p, "c20");
  const [odds, words] = [c.querySelector(".outcomes")!, c.querySelector(".foot-words")!];
  for (const part of [odds, words]) Object.assign(part, { scrollHeight: 300, clientHeight: 100, scrollTop: 0 });
  const moved: number[] = [];
  Object.assign(globalThis, { getComputedStyle: () => ({ bottom: "120px" }) });
  Object.assign(window, { innerHeight: 640, scrollBy: (_x: number, y: number) => { moved.push(y); } });
  Object.assign(send(c), { rect: { top: 650, bottom: 738, left: 0, right: 360, width: 360, height: 88 } });
  assert.deepEqual(moved, [], "nothing moves on opening a card");
  send(c).click();
  await wait(20);
  assert.deepEqual([moved, odds.classList.contains("more"), words.classList.contains("more")], [[226], true, true]);
}

// the fake DOM lays nothing out, so the rules that hold Send on screen and fade what runs past are read; a render measured them
const rules = (file: string): string => readFileSync(`src/reset/css/${file}.css`, "utf8");
const has = (file: string, rule: RegExp): void => { assert.ok(rule.test(rules(file)), `${file}.css has no ${String(rule)}`); };
has("party", /^\.party-foot \{ display: flex; flex-direction: column; box-sizing: border-box; max-height: calc\(100dvh - [^;]*var\(--bar-h\)\); \}$/m);
for (const part of ["outcomes", "foot-words"]) has("party", new RegExp(`^\\.${part} \\{[^}]*overflow-y: auto`, "m"));
has("party", /^\.party-foot > \.main-button \{ flex: none;/m);
// a place's page has its Back bar where the home screen has its tabs, so the foot stands above that bar there, wide screens too
has("places", /^\.visit-page \{ --bar-h: [^}]*env\(safe-area-inset-bottom\)/m);
has("places", /^\.visit-page \.party-foot \{ bottom: var\(--bar-h\); max-height: [^}]*var\(--bar-h\)\); \}$/m);
// an open card's sheet stands beside the page's columns, not in the home screen (work/onesheet.ts), so it says the height itself:
// without one a phone's foot sticks to nothing, and Send is below the screen
has("party", /^\.card-sheet \{ --bar-h: [^}]*env\(safe-area-inset-bottom\)/m);
// the sheet's Close bar is that height at every text size, and no rule stands the foot lower: else a wide page's foot lies over Close
has("party", /^\.card-sheet > \.sheet-actions \{ box-sizing: border-box; height: var\(--bar-h\); \}$/m);
assert.deepEqual([...rules("party").matchAll(/\.party-foot \{[^}]*?[ {;]bottom: ([^;}]+)/g)].map((m) => m[1]!.trim()), ["var(--bar-h)"]);
has("questions", /^\.moved \{ max-height: \d+dvh; overflow-y: auto; \}$/m);
has("shell", /^\.more \{[^}]*mask-image: linear-gradient/m);

// a card that waits for somebody hurt says it closed as it says it opened, and the time counts down
const waiting = payload<Wire["Shown"]>("sending/board");
const kept = { person: "p02", name: "Sunniva Attercliffe", because: "That can't be done now." };
const days = { person: "p02", name: "Sunniva Attercliffe", bed_until: waiting.view.at + 2 * 86_400, work_until: waiting.view.at + 5 * 86_400 };
Object.assign(waiting.view.cards.find((x) => x.card === "c21")!, { cannot_go: [kept], hurts: [days] });
p = await page(["sending/board"], (s) => {
  const party = s.party;
  s.open = () => Promise.resolve(waiting);
  s.party = async (r) => {
    const got = await party(r);
    return r.card === "c21" && got.kind === "party" ? { ...got, party: { ...got.party, hurts: [days], cannot_go: [kept] } } : got;
  };
});
const why = "Hurt, up in 2 days. Can work a full day in 5 days.";
assert.deepEqual(card(p, "c21").querySelectorAll(".card-need").map((n) => n.textContent), [`Sunniva Attercliffe: ${why}`]);
c = await open(p, "c21");
assert.equal(person(c, "p02").querySelector(".why-kept")!.textContent, why);

// there is no room for more: said by itself where nothing keeps the party from going, and to a tap on somebody there is no place for
const rope = { reason: "The rope is wet.", unfelt: null, unmet: [], halves: [], short: [], waits_for: [] };
for (const blocked of [null, rope]) {
  p = await page(["sending/board"], (s) => {
    const party = s.party;
    s.party = async (r) => { const got = await party(r); return got.kind === "party" ? { ...got, party: { ...got.party, blocked, cannot_go: [] } } : got; };
  });
  c = await open(p, "c20");
  person(c, "p05").click();
  await wait();
  assert.equal(note(c), blocked ? "The rope is wet." : "No room for more");
  person(c, "p06").click();
  assert.equal(note(c), blocked ? "The rope is wet. No room for more" : "No room for more");
  person(c, "p05").click();
  await wait();
  assert.equal(note(c), blocked ? "The rope is wet." : "", "with a place free again there is nothing to say of room");
}
