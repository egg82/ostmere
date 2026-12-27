// The mix page (SC37 to SC43): shares by button and number, the server's forecast, undo and drafts, a goal's store, people,
// the day's claims, a full store and a card that is gone.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { Drafts, edited, fresh, stepped, undone } from "../../src/reset/mixes/drafts";
import { Editing } from "../../src/reset/mixes/editing";
import { alike, holds, idleOf, joined, kept, typed, withShare, type Part } from "../../src/reset/mixes/shares";
import { FakeEvent, type FakeEl } from "../fake-dom";
import { add, adding, all, button, edit, fromMore, headName, idle, listed, nudge, one, press, rows, save, shares, type, undo } from "./mixes/editor/helpers";
import { page, payload, wait, type Page, choose } from "./page";

// the shares
const c = (card: string, share: number): Part => ({ kind: "card", card, share, name: null, finished: false });
const two = [c("a", 416), c("b", 9000)];
assert.equal(idleOf(withShare(two, { kind: "card", id: "z" }, 100)), 484);
assert.deepEqual(kept(withShare(two, { kind: "card", id: "a" }, 0)), [c("b", 9000)]);
assert.deepEqual(["4", "4.16", "4,5 %", "100", "101", "-1", "", "4.166"].map(typed), [400, 416, 450, 10_000, null, null, null, null]);
assert.ok(alike(two, [c("a", 416), c("z", 0), c("b", 9000)]) && !alike(two, [c("a", 417), c("b", 9000)]));
assert.ok(!alike(two, [c("b", 9000), c("a", 416)]), "their order is the player's: moved, it is an edit");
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

const opened = async (names: string[], change?: Parameters<typeof page>[1]): Promise<Page> => {
  const p = await page(names, change);
  press(one(p, ".th-edit"));
  return p;
};
/** Where a rule runs another mix, the player's own stands second in the list. */
const theirs = async (names: string[], change?: Parameters<typeof page>[1]): Promise<Page> => {
  const p = await page(names, change);
  press(all(p, ".th-head .tq-side")[1]!);
  return p;
};
const hidden = (p: Page): boolean => save(p).hidden;
const rowTexts = (p: Page): string[] => rows(p).map((r) => r.textContent);
/** Presses the tile of this card, with "Add job" first where the tiles are not out. */
const addCard = (p: Page, card: string): void => {
  if (!adding(p)) press(one(p, ".mt-add"));
  press(all(p, ".mix-tile").find((t) => t.dataset["part"] === `card:${card}`)!);
};
const set = (p: Page, selector: string, to: string, ...events: string[]): void => {
  Object.assign(one(p, selector), { value: to });
  for (const e of events) one(p, selector).dispatchEvent(new FakeEvent(e));
};
const refused = (p: Page): FakeEl => one(p, ".mt-under > .refused");
/** The server's preview of the mix as saved lands the goal when `mixes/small` does, so that an edit's preview moves it, and wastes what
 * that view does. */
const asSaved: Parameters<typeof page>[1] = (server) => {
  const preview = server.preview.bind(server);
  server.preview = async (request) => {
    const got = await preview(request) as Wire["Preview"];
    const rows_full = payload<Wire["Shown"]>("mixes/small").view.days.map((d) => ({ owner: d.owner, full: d.full }));
    return request.as_saved ? { ...got, rows_full, landings: [{ ...got.landings[0]!, lands_at: got.landings[0]!.lands_at! + 86_400 }] } : got;
  };
};

// a tap is five in a hundred, out of idle time while there is any and then from the largest; then by number
const SMALL = ["mixes/small", "mixes/small_after"];
let p = await opened(SMALL, asSaved);
nudge(p, 0, "more");
nudge(p, 1, "less");
type(p, 0, "47");
type(p, 1, "23");
type(p, 2, "7.25");
assert.deepEqual(shares(p), ["47%", "23%", "7%"]);
assert.equal(idle(p), "23%");
type(p, 2, "11");
undo(p);
assert.equal(shares(p)[2], "7%");
await wait(200);
assert.equal(p.server.asked.length, 0, "nothing is saved while editing");
assert.equal(one(p, ".mt-goal").children.at(-1)!.textContent, "in now 3 \u2192  after 2 days");
assert.equal(one(p, ".mt.open .mt-does > li").textContent, "marbles full now 1.6 \u2192  after 0.9 an hour wasted", "the waste is the edit's, not today's");

// leaving keeps the draft; saving sends it once, and there is nothing left to save
press(button(p, "\u2039"));
assert.equal(p.root.querySelector(".mix-page"), null);
press(one(p, ".th-edit"));
assert.equal(shares(p)[2], "7%");
press(save(p));
await wait(20);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "save_mix", mix: "m1", name: null, parts: [c("c00", 4700), c("c01", 2300), c("c04", 725)] }]);
assert.equal(hidden(p), true);

// a mix with a card that is gone: named, greyed, and right again once the card is out
choose(p, ".head-pick", "p01");
assert.equal(one(p, ".mix-notice").textContent, "Repaint the weathercock is over, so this mix has stopped. Gild the weathercock takes its place.");
assert.ok(one(p, ".mix-page").classList.contains("cannot-run"));
type(p, 1, "0");
assert.equal(one(p, ".mix-page").classList.contains("cannot-run"), false);

// a draft whose mix was changed elsewhere says so and isn't saved until one of the two is picked
p = await opened(SMALL);
nudge(p, 0, "less");
const { view } = payload<Wire["Shown"]>("mixes/small_changed");
p.server.act = () => Promise.resolve({ kind: "refused", why: "stale", blocked: null, cannot_go: [], view: { ...view, actions: 400 } });
press(save(p));
await wait(20);
assert.equal(one(p, ".mix-twice").hidden, false);
assert.equal(refused(p).textContent, "Something changed before that went through, so nothing was done. Here's how things stand now.");
assert.deepEqual([shares(p)[0], hidden(p)], ["45%", true]);
press(all(p, ".twice-one")[0]!);
assert.deepEqual([shares(p)[0], one(p, ".mix-twice").hidden], ["40%", true]);

// late answers: one question is out at a time, and the answer to an older edit is never shown. The mix isn't on, so what it was is asked as saved, and is answered
const after = payload<Wire["Preview"]>("preview");
const landing = (days: number): Wire["Preview"] => ({ ...after, landings: [{ ...after.landings[0]!, lands_at: 17_280_000 + days * 86_400 }] });
const answers: ((got: Wire["Preview"]) => void)[] = [];
p = await theirs(["largest_mix"], (server) => {
  server.preview = (request) => (request.trying.some((a) => a.kind === "save_mix") ? new Promise((done) => { answers.push(done); }) : Promise.resolve(landing(2)));
});
nudge(p, 0, "less");
await wait(170);
nudge(p, 0, "more"); // a second less is no edit: the first left it at none
await wait(170);
assert.equal(answers.length, 1, "the newest waits for the one that is out");
answers[0]!(landing(5));
await wait();
assert.ok(!one(p, ".mt-goal").textContent.includes("5 days"), one(p, ".mt-goal").textContent);
assert.equal(answers.length, 2, "and goes when that one is back");
answers[1]!(landing(9));
await wait();
assert.ok(one(p, ".mt-goal").textContent.includes("9 days") && !one(p, ".mt-goal").textContent.includes("5 days"));

// the day over: what is claimed, what fails, who is free; the claims are the player's alone
assert.deepEqual(one(p, ".day-words").children.slice(0, 3).map((n) => n.textContent),
  ["Already spoken for: 115% of your day", "15% over. Carrying the ladder home won't get done.", "People free: 3 \u00b7 Jobs that need somebody: 5"]);
choose(p, ".head-pick", "g1");
assert.equal(one(p, ".day-words").children.length, 1);

// the last to be filled is the first to fail, and a claim the sheets have no word for is only counted
const words = async (...claims: [string | null, number, boolean][]): Promise<[string, string][]> => {
  const over = payload<Wire["Shown"]>("largest_mix");
  over.view.bar = { claims: claims.map(([name, share, fails], i) => ({ source: `r${i}`, name, share, fails })), hands: null, idle: 0, empty: [] };
  const drawn = await opened(["largest_mix"], (server) => { server.open = () => Promise.resolve(over); });
  return one(drawn, ".day-words").children.slice(0, -1).map((n) => [n.textContent, n.className]);
};
assert.deepEqual(await words(["The gate", 7000, true], ["The well", 5000, true]),
  [["Already spoken for: 120% of your day", ""], ["20% over. The well, The gate won't get done.", "day-over"]]);
assert.deepEqual(await words(["The gate", 7000, false], [null, 5000, true]), [["Already spoken for: 120% of your day", "day-over"]]);

// SC40: the goal's store on its line shows the cards that make it, and the same tap goes back
const rope = structuredClone(payload<Wire["Shown"]>("largest_mix"));
const made = rope.view.cards.find((c) => c.card === "c05")!.gives[0]!.id;
const holding = rope.view.stores.find((s) => s.store === made)!;
const moves = { ...after, landings: [{ ...after.landings[0]!, lands_at: rope.view.at + 9 * 86_400, short_of: { id: made, name: holding.name } }] };
p = await theirs(["largest_mix"], (server) => {
  server.open = () => Promise.resolve(rope);
  server.preview = (request) => Promise.resolve(request.as_saved ? { ...moves, landings: [{ ...moves.landings[0]!, lands_at: rope.view.at + 2 * 86_400 }] } : moves);
});
nudge(p, 0, "less");
await wait(200);
press(one(p, ".mt-short"));
assert.deepEqual(all(p, ".mix-tile").map((t) => t.dataset["part"]), ["card:c05"]);
assert.equal(one(p, ".mt-short").getAttribute("aria-expanded"), "true");
press(one(p, ".mt-short"));
assert.equal(one(p, ".mt-offer").hidden, true);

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
assert.deepEqual([listed(p), headName(p), one(p, ".mix-head .mix-new").textContent], [[], "New mix", "New mix"]);
// SC39: what the first mix would do shows before it is saved, as an edit of any other does
const maker = none.view.cards.find((c) => c.gives.some((g) => g.id === slow.store))!.card;
addCard(p, maker);
await wait(200);
assert.ok(/\+0\.04(?!\d)/.test(rowTexts(p)[0]!), "a slow rate is never written as nought, and has two places");
assert.deepEqual(foreseen.at(-1)!.map((a) => a.kind), ["save_mix", "run_mix"]);
assert.ok(foreseen.at(-1)!.every((a) => a.kind !== "save_mix" || a.name === null), "the server names a new mix that the player hasn't");
assert.equal(hidden(p), false);

// SC40: the forecast says when a store fills or runs out, past its day by that day's pace; with no time from it, nothing of it moved: "over" the day
const inSeconds = (at: number, s: { fills?: number; empties?: number }): object => ({ ...(s.fills ? { fills_at: at + s.fills } : {}), ...(s.empties ? { empties_at: at + s.empties } : {}) });
const beyond = async (rate: number, now: Partial<Wire["Motion"]>, looked: { fills?: number; empties?: number } = {}): Promise<string> => {
  const shown = structuredClone(none);
  shown.view.stores = [{ ...shown.view.stores[0]!, cap: 3_600_000_000, fills_at: null, empties_at: null, now: { since: shown.view.at, value: 0, rate: 40, limit: 3_600_000_000, ...now } }];
  const got = { ...quicker, until_at: shown.view.at + 86_400, stores_after: [{ store: slow.store, rate, day_rate: null, fills_at: null, empties_at: null, ...inSeconds(shown.view.at, looked) }] };
  const q = await opened(["quiet"], (server) => { server.open = () => Promise.resolve(shown); server.preview = () => Promise.resolve(got); });
  addCard(q, maker);
  await wait(200);
  // the open row's line for the store: its name, then when it is full or out, then its rate
  const line = one(q, ".mt-does > li > span").textContent;
  return line.replace(shown.view.stores[0]!.name, "").replace(/^,? /, "").trim();
};
assert.equal(await beyond(1000, {}, { fills: 42 * 86_400 }), "full in about 42 days");
assert.equal(await beyond(-1000, { value: 2_592_000_000 }, { empties: 30 * 86_400 }), "empty in about 30 days");
assert.equal(await beyond(1000, {}), "over 1 day");
assert.equal(await beyond(-1000, { value: 2_592_000_000 }), "over 1 day");
assert.equal(await beyond(-1000, { value: 2_592_000_000 }, { fills: 3 * 86_400 }), "full in about 3 days", "it fell at the start and filled over the day");
assert.equal(await beyond(10_000, {}, { empties: 7200 }), "empty in 2 hours", "it rises now and runs out later");
// a batch comes in and fills it for a moment, while the rest of the day uses it up: what is said goes with the rate beside it
assert.equal(await beyond(-1000, { value: 2_592_000_000 }, { fills: 2, empties: 7200 }), "empty in 2 hours");
assert.equal(await beyond(1000, {}, { fills: 7200, empties: 2 }), "full in 2 hours");
assert.equal(await beyond(0, {}, { fills: 2 }), "full in 2s", "with no rate, what comes in is all there is to say");
assert.equal(await beyond(-1000, { value: 3_600_000_000 }, { fills: 2 }), "over 1 day", "a store that is falling is never said to fill for what it did at the start");

// adding: the first share is an equal slice, out of the idle time and then from the others in proportion
const card = (id: string): { kind: "card"; id: string } => ({ kind: "card", id });
assert.deepEqual(joined([c("a", 5000), c("b", 5000)], card("z")), [c("a", 3333), c("b", 3334), c("z", 3333)]);
assert.deepEqual(joined([c("a", 6000), c("b", 3000)], card("z")), [c("a", 4444), c("b", 2223), c("z", 3333)]);
assert.deepEqual(joined([c("a", 2000), c("b", 1000)], card("z")), [c("a", 2000), c("b", 1000), c("z", 3333)]);
assert.deepEqual(joined([c("a", 0), c("b", 10_000)], card("z")), [c("a", 0), c("b", 5000), c("z", 5000)]);
for (const full of [[9998, 1, 1], [3333, 3333, 3334], [1, 9999]]) assert.equal(idleOf(joined(full.map((s, i) => c(`c${i}`, s)), card("z"))), 0);

// a press on a card outside the mix adds it, each row says what its share was, and one undo gives it all back
p = await opened(SMALL);
fromMore(p, "Share evenly");
const before = shares(p), was = before.length;
add(p);
assert.equal(rows(p).length, was + 1);
assert.ok(rows(p)[0]!.querySelector(".change > .was"), "the row says what it gave");
undo(p);
assert.deepEqual(shares(p), before);

// a copy is named before it is made: the name typed is the copy's, and the mix it was made from keeps its own
const submit = (p: Page): void => { one(p, ".mt-sheet").dispatchEvent(new FakeEvent("submit")); };
p = await opened(SMALL);
press(one(p, ".mt-more-open"));
set(p, ".ask-name", " Fridays ", "input", "change");
await wait(20);
assert.equal(p.server.asked.length, 0, "leaving the field asks nothing yet: what is pressed next says what the name is for");
press(button(p, "Save as new"));
await wait(20);
assert.deepEqual(p.server.asked.map((a) => [a.action.kind, "name" in a.action ? a.action.name : null]), [["save_mix", "Fridays"]]);
assert.equal(one(p, ".mt-shade").hidden, true);

// a new name is kept by Enter, and by closing the sheet; an empty one is not
for (const keep of [submit, (q: Page): void => { press(one(q, ".mt-sheet .sheet-actions > button")); }]) {
  p = await opened(SMALL);
  press(one(p, ".mt-more-open"));
  set(p, ".ask-name", " ", "input");
  keep(p);
  assert.equal(p.server.asked.length, 0);
  press(one(p, ".mt-more-open"));
  set(p, ".ask-name", " Fridays ", "input");
  keep(p);
  await wait(20);
  assert.deepEqual(p.server.asked.map((a) => [a.action.kind, "name" in a.action ? a.action.name : null]), [["save_mix", "Fridays"]]);
}

// deleting asks first and says who else has the mix; a rule that runs it goes with it
p = await opened(SMALL);
fromMore(p, "Delete mix");
assert.deepEqual([one(p, ".ask-title").textContent, one(p, ".ask-users").hidden], ["Delete Weekdays? You can't get it back.", true]);
press(button(p, "Keep it"));
assert.equal(one(p, ".mt-shade").hidden, true);
edit(p, payload<Wire["Shown"]>("mixes/small").view.mixes.find((m) => m.mix === "m2")!.name);
fromMore(p, "Delete mix");
assert.equal(one(p, ".ask-users").textContent, "Also used by Bertrand Attercliffe");
assert.equal(p.server.asked.length, 0);
press(one(p, ".mt-sheet .main-button"));
await wait(20);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "delete_mix", mix: "m2" }]);
assert.ok(!listed(p).includes(payload<Wire["Shown"]>("mixes/small").view.mixes.find((m) => m.mix === "m2")!.name));
const ruledView = structuredClone(payload<Wire["Shown"]>("mixes/small").view);
ruledView.days[1]!.rules = [{ kind: "mix", and_when: null, when: { kind: "store", store: "s04", over: true, comes_on: { kind: "units", units: 1 }, lets_go: { kind: "units", units: 0 }, name: "marbles" }, mix: "m1" }];
assert.deepEqual(new Editing(ruledView, new Drafts(null)).users, { people: ["Bertrand Attercliffe"], mixes: [], ruled: true });

// no answer: the line says so and the button asks again
p = await opened(SMALL);
nudge(p, 0, "less");
const answered = p.server.act;
p.server.act = () => Promise.reject(new Error("no network"));
press(save(p));
await wait(20);
assert.equal(refused(p).textContent, "The game didn't answer. What you did may not have been saved.");
assert.equal(shares(p)[0], "45%");
p.server.act = answered;
press(button(p, "Try again"));
await wait(20);
assert.equal(p.server.asked[0]!.action.kind, "save_mix");
assert.equal(refused(p).hidden, true);

// a place named in the head opens over the mix page, and Back is the mix page again
p = await opened(SMALL);
press(one(p, ".goal-line"));
assert.equal(p.root.querySelector(".mix-page"), null);
press(one(p, ".visit-page > .foot-bar > button"));
await wait(5);
assert.ok(one(p, ".mix-page"));

// a store nobody has counted says so, with no number, on its row and under the goal it holds back
const unsure = structuredClone(payload<Wire["Shown"]>("mixes/small"));
const limit = after.landings[0]!.short_of!;
unsure.view.stores.find((s) => s.store === limit.id)!.now = null;
p = await opened(SMALL, (server) => { asSaved(server); server.open = () => Promise.resolve(unsure); });
nudge(p, 0, "less");
await wait(200);
assert.ok([...rowTexts(p), ...all(p, ".mt.plain").map((r) => r.textContent)].some((t) => t.includes(`${limit.name}, Not counted yet`)));
assert.equal(one(p, ".mt-short").textContent, limit.name);
