// The row over the cards is today's HANDS row: with a mix, its bar, its name and Edit; with none, its parts as chips and New mix.
// One tap on it opens the mix, what the running tile shows isn't said again, and what is more than today's has its place in it.
// "+ Plan" is in the mix's page.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day").view;
const part = (card: string, share: number) => ({ kind: "card" as const, card, share, name: base.cards.find((c) => c.card === card)!.name, finished: false });
const main = { mix: "m", name: "Main", parts: [part(base.cards[0]!.card, 6000), part(base.cards[1]!.card, 4000)], retired: null };
const over = { ...main, mix: "n", name: "Night", parts: [part(base.cards[0]!.card, 10_000)] };
const day = { ...base.days[0]!, active: "m", running: "m" };

const up = (change: Partial<Wire["View"]>): Promise<Page> => page(["first_day"], (server) => {
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes: [main, over], days: [day], ...change } });
});
const all = (p: Page, selector: string): FakeEl[] => p.root.querySelectorAll(selector);
const texts = (p: Page, selector: string): string[] => all(p, selector).filter((n) => !n.hidden).map((n) => n.textContent);
const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };

// a mix runs
let p = await up({});
assert.equal(all(p, ".to-day.hands").length, 1, "today's row");
assert.equal(texts(p, ".to-day .hands-label").length, 1);
assert.deepEqual(texts(p, ".to-day .hands-mix-name"), ["Main"]);
assert.deepEqual(all(p, ".to-day .twice-seg").map((n) => n.className), ["twice-seg hue-0", "twice-seg hue-1"]);
assert.deepEqual([texts(p, ".to-day .hands-edit").length, texts(p, ".to-day .offer-both"), texts(p, ".to-day .offer-name")], [1, [], []], "the tiles name the cards");
assert.deepEqual([texts(p, ".to-day .day-over"), texts(p, ".to-day .hands-draft"), texts(p, ".to-day .hands-then")], [[], [], []], "nothing to say, so nothing said");
assert.equal(all(p, ".plan-open").length, 0, "+ Plan is not on the work page");
press(all(p, ".to-day")[0]!);
assert.equal(all(p, ".mix-page").length, 0, "the row itself is nothing to press");
press(all(p, ".mix-entry button")[0]!);
assert.ok(all(p, ".mix-page").length === 1, "one tap opens the mix");
assert.equal(all(p, ".mix-page .plan-open").length, 1, "+ Plan is in it");

// a rule has put another mix over the player's
p = await up({ days: [{ ...day, running: "n" }] });
assert.deepEqual([texts(p, ".to-day .hands-mix-name"), texts(p, ".to-day .hands-then")], [["Night"], ["then Main"]]);
assert.equal(all(p, ".to-day .twice-seg").length, 1, "the bar is what runs");

// more is spoken for than there is day
const claim = (share: number, fails: boolean) => ({ source: "e", name: "The roof", share, fails });
p = await up({ bar: { claims: [claim(9000, false), claim(2000, true)], hands: null, idle: 0, empty: [] } });
assert.deepEqual(texts(p, ".to-day .day-over"), ["10% over. The roof won't get done."]);
p = await up({ bar: { claims: [claim(9000, false)], hands: null, idle: 0, empty: [] } });
assert.deepEqual(texts(p, ".to-day .day-over"), []);

// a part that nothing can take now is empty, and how much is idle is said (SC43)
const [first, second] = main.parts.map((x) => x.card) as [string, string];
const idling = (idle: number, ...empty: string[]): Partial<Wire["View"]> => ({ bar: { claims: [], hands: null, idle, empty } });
const segs = (): string[] => all(p, ".to-day .twice-seg").map((n) => n.className);
p = await up(idling(5960, first));
assert.deepEqual([segs(), texts(p, ".to-day .hands-idle")], [["twice-seg hue-0 empty", "twice-seg hue-1"], ["idle 60%"]]);
p = await up(idling(1000));
assert.deepEqual([segs(), texts(p, ".to-day .hands-idle")], [["twice-seg hue-0", "twice-seg hue-1"], []], "what the mix itself leaves");
p = await up({ ...idling(10_000, first, second), mixes: [{ ...over, parts: [{ kind: "mix", mix: "m", share: 5000 }, part(second, 5000)] }, main], days: [{ ...day, running: "n" }] });
assert.deepEqual(segs(), ["twice-seg hue-0 empty", "twice-seg hue-1 empty"], "a mix in it with nothing to do");

// a full store whose job is still worked on is said once, the first in the mix's order, also for a mix inside the mix
const full = (card: string, name: string) => ({ card, store: name, name, wasted: 1, one: null });
const wasted = (): string[] => texts(p, ".to-day .hands-wasted");
const room = (item: string): string => `Full: ${item}`;   // as the job's own card says it
p = await up({ days: [{ ...day, full: [full(second, "salt"), full(first, "clay")] }] });
assert.deepEqual(wasted(), [room("clay")]);
p = await up({ mixes: [{ ...over, parts: [{ kind: "mix", mix: "m", share: 10_000 }] }, main], days: [{ ...day, running: "n", full: [full(second, "salt")] }] });
assert.deepEqual(wasted(), [room("salt")]);
p = await up({ days: [{ ...day, full: [full("gone", "salt")] }] });
assert.deepEqual(wasted(), [], "nobody in the mix works for it");
p = await up({ days: [{ ...day, running: null, full: [full(first, "salt")] }] });
assert.deepEqual(wasted(), [], "no mix runs");

// no mix yet: a new one left unsaved shows its parts as chips
p = await up({ mixes: [], days: [{ ...day, active: null, running: null }] });
assert.deepEqual([texts(p, ".to-day .offer-both"), texts(p, ".to-day .offer-name"), texts(p, ".to-day .hands-edit")], [["New mix"], [], []]);
press(all(p, ".mix-entry button")[0]!);
const added = [0, 1].map(() => {
  press(all(p, "button").find((b) => b.textContent === "Add")!);
  const tile = all(p, ".mix-tile")[0]!;
  press(tile);
  return tile.querySelector(".tile-name")!.textContent;
});
press(all(p, "button").find((b) => b.textContent === "\u2039")!);
assert.deepEqual(texts(p, ".to-day .offer-name"), added);
assert.deepEqual(all(p, ".to-day .offer-name").map((n) => n.className), ["offer-name hue-0", "offer-name hue-1"]);
assert.deepEqual(texts(p, ".to-day .offer-plus"), ["+"]);
assert.deepEqual([texts(p, ".to-day .hands-draft"), texts(p, ".to-day .offer-both")], [["Not saved yet"], ["New mix"]]);
