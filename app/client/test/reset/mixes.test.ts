// The mix page (SC37 to SC43): shares by button, number and slider, the server's forecast, undo and drafts, a goal's store, people,
// the day's claims, a full store and a card that is gone.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { Drafts, edited, fresh, stepped, undone } from "../../src/reset/mixes/drafts";
import { Editing } from "../../src/reset/mixes/editing";
import { alike, holds, idleOf, joined, kept, nudged, typed, withShare, type Part } from "../../src/reset/mixes/shares";
import { FakeEvent, type FakeEl } from "../fake-dom";
import { page, payload, wait, type Page } from "./page";

// the shares: whole percents from any start, never past the idle time, and no other card moves
const c = (card: string, share: number): Part => ({ kind: "card", card, share });
const two = [c("a", 416), c("b", 9000)];
assert.deepEqual([nudged(416, 1), nudged(416, -1), nudged(500, 1), nudged(500, -1)], [500, 400, 600, 400]);
assert.deepEqual(withShare(two, { kind: "card", id: "a" }, 5000), [c("a", 1000), c("b", 9000)]);
assert.equal(idleOf(withShare(two, { kind: "card", id: "z" }, 100)), 484);
assert.deepEqual(kept(withShare(two, { kind: "card", id: "a" }, 0)), [c("b", 9000)]);
assert.deepEqual(["4", "4.16", "4,5 %", "100", "101", "-1", "", "4.166"].map(typed), [400, 416, 450, 10_000, null, null, null, null]);
assert.ok(alike(two, [c("b", 9000), c("a", 416), c("z", 0)]) && !alike(two, [c("a", 417), c("b", 9000)]));
const mixes = payload<Wire["Shown"]>("largest_mix").view.mixes;
assert.deepEqual([holds(mixes, "m2", "m1"), holds(mixes, "m1", "m2")], [true, false]);

// a drag is one step back; a draft outlives the page and knows when its mix has changed
let d = stepped(fresh(two), [c("a", 300), c("b", 9000)], false);
d = stepped(stepped(d, [c("a", 200), c("b", 9000)], true), [c("a", 100), c("b", 9000)], false);
assert.deepEqual([undone(d).now[0]!.share, undone(undone(d)).now[0]!.share, edited(undone(undone(d)))], [200, 416, false]);
const store = new Map<string, string>();
const shelf = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => { store.set(k, v); } };
new Drafts(shelf).keep("m", d);
const again = new Drafts(shelf);
assert.deepEqual(again.of("m", two).now, d.now);
assert.deepEqual([again.elsewhere("m", two), again.elsewhere("m", [c("a", 5000)])], [false, true]);
assert.deepEqual(new Drafts({ ...shelf, getItem: () => "not json" }).of("m", two).now, two);

const one = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;
const all = (p: Page, selector: string): FakeEl[] => p.root.querySelectorAll(selector);
const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const button = (p: Page, says: string): FakeEl => all(p, "button").find((b) => b.textContent === says)!;
const opened = async (names: string[], change?: Parameters<typeof page>[1]): Promise<Page> => {
  const p = await page(names, change);
  press(one(p, ".to-day"));
  return p;
};
const shares = (p: Page): string[] => all(p, ".tile-share").map((s) => s.textContent);
/** A property that only the real controls have, and the stand-in holds as it was set. */
const held = (node: FakeEl, what: "value" | "disabled"): unknown => Reflect.get(node, what);
const set = (p: Page, selector: string, to: string, ...events: string[]): void => {
  Object.assign(one(p, selector), { value: to });
  for (const e of events) one(p, selector).dispatchEvent(new FakeEvent(e));
};

// each card of a mix to an exact share by buttons alone, then by number, then by slider
const SMALL = ["mixes/small", "mixes/small_after"];
let p = await opened(SMALL);
for (const [i, aim] of [[0, 47], [1, 23], [2, 12]] as const) {
  press(all(p, ".mix-tile")[i]!);
  for (let n = 0; n < 60 && shares(p)[i] !== `${aim}%`; n += 1) press(all(p, ".dock-nudge")[parseFloat(shares(p)[i]!) > aim ? 0 : 1]!);
}
assert.deepEqual(shares(p), ["47%", "23%", "12%"]);
set(p, ".dock-number", "7.25", "change");
assert.deepEqual([shares(p)[2], held(one(p, ".dock-number"), "value")], ["7.3%", "7.25"]);
set(p, ".dock-slider", "9", "input");
set(p, ".dock-slider", "11", "input", "change");
assert.equal(shares(p)[2], "11%");
press(button(p, "\u21b6"));
assert.equal(shares(p)[2], "7.3%", "a drag is undone whole");
await wait(200);
assert.equal(p.server.asked.length, 0, "nothing is saved while editing");
assert.equal(one(p, ".goal-name").parentElement!.querySelector(".change")!.textContent, "now in 3 days \u2192  after in 2 days");
assert.ok(one(p, ".effect-full").textContent.includes("Full: marbles, 0.9 marbles an hour wasted"), "the waste is the edit's, not today's");

// leaving keeps the draft; saving sends it once, and there is nothing left to save
press(button(p, "\u2039"));
assert.equal(p.root.querySelector(".mix-page"), null);
press(one(p, ".to-day"));
assert.equal(shares(p)[2], "7.3%");
press(button(p, "Save"));
await wait(20);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "save_mix", mix: "m1", name: null, parts: [c("c00", 4700), c("c01", 2300), c("c04", 725)] }]);
assert.equal(held(button(p, "Save"), "disabled"), true);

// a mix with a card that is gone: named, greyed, and right again once the card is out
set(p, ".head-pick", "p01", "change");
assert.equal(one(p, ".mix-notice").textContent, "Repaint the weathercock is no longer done, so this mix can't run. Take it out and the mix runs again.");
assert.ok(one(p, ".mix-page").classList.contains("cannot-run"));
press(all(p, ".mix-tile")[1]!);
set(p, ".dock-number", "0", "change");
assert.equal(one(p, ".mix-page").classList.contains("cannot-run"), false);

// a draft whose mix was changed elsewhere says so and isn't saved until one of the two is picked
p = await opened(SMALL);
press(all(p, ".dock-nudge")[0]!);
const { view } = payload<Wire["Shown"]>("mixes/small_changed");
p.server.act = () => Promise.resolve({ kind: "refused", why: "stale", blocked: null, cannot_go: [], view: { ...view, actions: 400 } });
press(button(p, "Save"));
await wait(20);
assert.equal(one(p, ".mix-twice").hidden, false);
assert.equal(one(p, ".mix-page > .refused").textContent, "Something changed before that went through, so nothing was done. Here's how things stand now.");
assert.deepEqual([shares(p)[0], held(button(p, "Save"), "disabled")], ["49%", true]);
press(all(p, ".twice-one")[0]!);
assert.deepEqual([shares(p)[0], one(p, ".mix-twice").hidden], ["40%", true]);

// late answers: the first question answered last is never shown
const answers: ((got: Wire["Preview"]) => void)[] = [];
p = await opened(["largest_mix"], (server) => { server.preview = () => new Promise((done) => { answers.push(done); }); });
press(all(p, ".dock-nudge")[0]!);
await wait(170);
press(all(p, ".dock-nudge")[0]!);
await wait(170);
const after = payload<Wire["Preview"]>("preview");
const landing = (days: number): Wire["Preview"] => ({ ...after, landings: [{ ...after.landings[0]!, lands_at: 17_280_000 + days * 86_400 }] });
assert.equal(answers.length, 2);
answers[1]!(landing(9));
await wait();
answers[0]!(landing(5));
await wait();
assert.ok(one(p, ".effect-goal").textContent.includes("in 9 days") && !one(p, ".effect-goal").textContent.includes("in 5 days"));

// the day over: what is claimed, what fails, who is free; the claims are the player's alone
assert.deepEqual(one(p, ".day-words").children.slice(0, 3).map((n) => n.textContent),
  ["Already spoken for: 115% of your day", "15% over. Carrying the ladder home won't get done.", "People free: 3 \u00b7 Jobs that need somebody: 5"]);
set(p, ".head-pick", "g1", "change");
assert.equal(one(p, ".day-words").children.length, 1);

// the last to be filled is the first to fail, and a claim the sheets have no word for is only counted
const words = async (...claims: [string | null, number, boolean][]): Promise<[string, string][]> => {
  const over = payload<Wire["Shown"]>("largest_mix");
  over.view.bar = { claims: claims.map(([name, share, fails], i) => ({ source: `r${i}`, name, share, fails })), hands: null };
  const drawn = await opened(["largest_mix"], (server) => { server.open = () => Promise.resolve(over); });
  return one(drawn, ".day-words").children.slice(0, -1).map((n) => [n.textContent, n.className]);
};
assert.deepEqual(await words(["The gate", 7000, true], ["The well", 5000, true]),
  [["Already spoken for: 120% of your day", ""], ["20% over. The well, The gate won't get done.", "day-over"]]);
assert.deepEqual(await words(["The gate", 7000, false], [null, 5000, true]), [["Already spoken for: 120% of your day", "day-over"]]);

// a goal's store shows the cards that make it, and the same tap goes back
press(all(p, ".effect-goal")[1]!);
assert.deepEqual(all(p, ".mix-tile").map((t) => t.dataset["part"]), ["card:c05"]);
assert.ok(button(p, "\u2039\u00a0\u00a0Cards that make rope"));
press(all(p, ".effect-goal")[1]!);
assert.equal(all(p, ".mix-tile").length, 24);

// with no mix yet the picker says that this is a new one
const none = payload<Wire["Shown"]>("quiet");
none.view.mixes = [];
const slow = none.view.stores.find((s) => s.now)!;
none.view.stores = [{ ...slow, sources: [{ ...slow.sources[0]!, rate: 40 }], now: { ...slow.now!, rate: 40 } }];
const quicker = { ...after, stores_after: [{ ...after.stores_after[0]!, store: slow.store, rate: 43 }] };
const foreseen: Wire["Action"][][] = [];
p = await opened(["quiet"], (server) => {
  server.open = () => Promise.resolve(none);
  server.preview = (request) => { foreseen.push(request.trying); return Promise.resolve(quicker); };
});
assert.deepEqual(all(p, ".head-pick")[1]!.querySelectorAll("option").map((o) => o.textContent), ["New mix"]);
// SC39: what the first mix would do shows before it is saved, as an edit of any other does
assert.ok(one(p, ".effect-store").textContent.includes("+0.04"), "a slow rate is never written as nought");
press(button(p, "Add"));
press(one(p, ".mix-tile"));
await wait(200);
assert.ok(one(p, ".effect-store").textContent.includes("+0.043"), "an edit that changes a rate never reads as no change");
assert.deepEqual(foreseen.at(-1)!.map((a) => a.kind), ["save_mix", "run_mix"]);
assert.ok(foreseen.at(-1)!.every((a) => a.kind !== "save_mix" || a.name), "the server refuses a new mix with no name");
assert.equal(held(one(p, ".mix-head").querySelector(".main-button")!, "disabled"), false);

// a store that fills or runs out past what the forecast looked at still says when, and one the forecast says won't, says nothing
const inSeconds = (at: number, s: { fills?: number; empties?: number }): object => ({ ...(s.fills ? { fills_at: at + s.fills } : {}), ...(s.empties ? { empties_at: at + s.empties } : {}) });
const beyond = async (rate: number, now: Partial<Wire["Motion"]>, looked: { fills?: number; empties?: number } = {}): Promise<string> => {
  const shown = structuredClone(none);
  shown.view.stores = [{ ...shown.view.stores[0]!, cap: 3_600_000_000, fills_at: null, empties_at: null, now: { since: shown.view.at, value: 0, rate: 40, limit: 3_600_000_000, ...now } }];
  const got = { ...quicker, until_at: shown.view.at + 14 * 86_400, stores_after: [{ store: slow.store, rate, fills_at: null, empties_at: null, ...inSeconds(shown.view.at, looked) }] };
  const q = await opened(["quiet"], (server) => { server.open = () => Promise.resolve(shown); server.preview = () => Promise.resolve(got); });
  press(button(q, "Add"));
  press(one(q, ".mix-tile"));
  await wait(200);
  return one(q, ".store-until").textContent;
};
assert.equal(await beyond(1000, {}), "full in 42 days");
assert.equal(await beyond(-1000, { value: 2_592_000_000 }), "empty in 30 days");
assert.equal(await beyond(10_000, {}), "", "the forecast looked there and it didn't fill");
assert.equal(await beyond(10_000, {}, { empties: 7200 }), "empty in 2 hours", "it rises now and runs out later");
// a batch comes in and fills it for a moment, while the rest of the day uses it up: what is said goes with the rate beside it
assert.equal(await beyond(-1000, { value: 2_592_000_000 }, { fills: 2, empties: 7200 }), "empty in 2 hours");
assert.equal(await beyond(1000, {}, { fills: 7200, empties: 2 }), "full in 2 hours");
assert.equal(await beyond(0, {}, { fills: 2 }), "full in 2s", "with no rate, what comes in is all there is to say");
assert.equal(await beyond(-1000, { value: 3_600_000_000 }, { fills: 2 }), "empty in 42 days", "a store that is falling is never said to fill");

// adding: the first share is an equal slice, out of the idle time and then from the others in proportion
const card = (id: string): { kind: "card"; id: string } => ({ kind: "card", id });
assert.deepEqual(joined([c("a", 5000), c("b", 5000)], card("z")), [c("a", 3333), c("b", 3334), c("z", 3333)]);
assert.deepEqual(joined([c("a", 6000), c("b", 3000)], card("z")), [c("a", 4444), c("b", 2223), c("z", 3333)]);
assert.deepEqual(joined([c("a", 2000), c("b", 1000)], card("z")), [c("a", 2000), c("b", 1000), c("z", 3333)]);
assert.deepEqual(joined([c("a", 0), c("b", 10_000)], card("z")), [c("a", 0), c("b", 5000), c("z", 5000)]);
for (const full of [[9998, 1, 1], [3333, 3333, 3334], [1, 9999]]) assert.equal(idleOf(joined(full.map((s, i) => c(`c${i}`, s)), card("z"))), 0);

// a press on a tile outside the mix adds it, each tile says what it gave, and one undo gives it all back
p = await opened(SMALL);
set(p, ".dock-number", "100", "change");
const before = shares(p);
press(button(p, "Add"));
press(all(p, ".mix-tile")[0]!);
assert.equal(all(p, ".mix-tile").length, before.length + 1);
assert.equal(all(p, ".mix-tile")[before.length]!.getAttribute("aria-checked"), "true", "the card added is the chosen one");
assert.ok(all(p, ".tile-gave").length > 0 && all(p, ".tile-gave")[0]!.textContent.startsWith("\u2212"));
press(button(p, "\u21b6"));
assert.deepEqual([shares(p), all(p, ".tile-gave").length], [before, 0]);

// a new mix is named before it is saved
const submit = (p: Page): void => { one(p, ".mix-ask").dispatchEvent(new FakeEvent("submit")); };
p = await opened(SMALL);
press(button(p, "Save as new"));
set(p, ".ask-name", " ", "input");
assert.equal(held(one(p, ".mix-ask > .main-button"), "disabled"), true);
submit(p);
set(p, ".ask-name", " Fridays ", "input");
assert.equal(p.server.asked.length, 0);
submit(p);
await wait(20);
assert.deepEqual(p.server.asked.map((a) => [a.action.kind, "name" in a.action ? a.action.name : null]), [["save_mix", "Fridays"], ["run_mix", null]]);
assert.equal(one(p, ".mix-ask").hidden, true);

// deleting asks first and says who else has the mix; a rule that runs it goes with it
p = await opened(SMALL);
press(button(p, "Delete mix"));
assert.deepEqual([one(p, ".ask-title").textContent, one(p, ".ask-users").hidden], ["Delete Weekdays? You can't get it back.", true]);
press(button(p, "Keep it"));
assert.equal(one(p, ".mix-ask").hidden, true);
Object.assign(all(p, ".head-pick")[1]!, { value: "m2" });
all(p, ".head-pick")[1]!.dispatchEvent(new FakeEvent("change"));
press(button(p, "Delete mix"));
assert.equal(one(p, ".ask-users").textContent, "Also used by Bertrand Attercliffe");
assert.equal(p.server.asked.length, 0);
submit(p);
await wait(20);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "delete_mix", mix: "m2" }]);
assert.equal(all(p, "option").filter((o) => held(o, "value") === "m2").length, 0);
const ruledView = structuredClone(payload<Wire["Shown"]>("mixes/small").view);
ruledView.days[1]!.rules = [{ kind: "mix", when: { kind: "store", store: "s04", over: true, level_units: 1, until_units: 0, name: "marbles" }, mix: "m1" }];
assert.deepEqual(new Editing(ruledView, new Drafts(null), "").users, { people: ["Bertrand Attercliffe"], mixes: [], ruled: true });

// no answer: the line says so and the button asks again
p = await opened(SMALL);
press(all(p, ".dock-nudge")[0]!);
const answered = p.server.act;
p.server.act = () => Promise.reject(new Error("no network"));
press(button(p, "Save"));
await wait(20);
assert.equal(one(p, ".mix-page > .refused").textContent, "The game didn't answer. What you did may not have been saved.");
assert.equal(shares(p)[0], "49%");
p.server.act = answered;
press(button(p, "Try again"));
await wait(20);
assert.equal(p.server.asked[0]!.action.kind, "save_mix");
assert.equal(one(p, ".mix-page > .refused").hidden, true);

// a place named in the head opens over the mix page, and Back is the mix page again
p = await opened(SMALL);
press(one(p, ".goal-line"));
assert.equal(p.root.querySelector(".mix-page"), null);
press(one(p, ".visit-page > .foot-bar > button"));
await wait(5);
assert.ok(one(p, ".mix-page"));

// a store nobody has counted says so, with no number, on its row and under the goal it holds back
const unsure = structuredClone(payload<Wire["Shown"]>("mixes/small"));
const limit = unsure.view.landings[0]!.short_of!;
unsure.view.stores.find((s) => s.store === limit.id)!.now = null;
p = await opened(SMALL, (server) => { server.open = () => Promise.resolve(unsure); });
const row = all(p, ".effect-store").find((r) => r.querySelector(".store-name")!.textContent === limit.name)!;
assert.deepEqual([row.querySelector(".change")!.textContent, row.querySelector(".store-until")!.textContent], ["Not counted yet", ""]);
assert.equal(one(p, ".goal-limit").textContent, limit.name);
