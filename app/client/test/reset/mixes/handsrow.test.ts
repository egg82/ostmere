// The head of the work column on a wide page: the mix's split with its percents, the mix's name, which is the list of mixes, and
// Edit. With no mix, the parts of the one begun and New mix. What the running tile shows isn't said again.
// "Next mix" is under it.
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

const shown = (): string[] => all(p, ".th-head .th-parts li").map((li) => `${li.querySelector(".th-part")!.textContent} ${li.querySelector("b")!.textContent}`.trim());
const segs = (): string[] => all(p, ".th-head .th-split > span").map((n) => n.className);
const names = main.parts.map((x) => x.name);

// a mix runs
let p = await up({});
assert.equal(all(p, ".th-head").length, 1);
assert.deepEqual(shown(), [`${names[0]} 60%`, `${names[1]} 40%`]);
assert.deepEqual(segs(), ["hue-0", "hue-1"]);
assert.deepEqual([texts(p, ".th-head .th-mix .th-name"), texts(p, ".th-head .th-edit"), texts(p, ".th-head .first")], [["Main"], ["Edit"], []]);
assert.deepEqual(texts(p, ".th-head .th-says span"), [], "nothing to say, so nothing said");
assert.equal(all(p, ".th-head .plan-open").length, 0, "Next mix is not in the head");
press(all(p, ".th-head")[0]!);
assert.equal(all(p, ".mix-page").length, 0, "the head itself is nothing to press");
press(all(p, ".th-edit")[0]!);
assert.ok(all(p, ".mix-page").length === 1, "Edit opens the mix");
assert.equal(all(p, ".mix-page .plan-open").length, 1, "+ Plan is in it");

// thirds stay thirds underneath and are said whole
p = await up({ mixes: [{ ...main, parts: [part(base.cards[0]!.card, 3333), part(base.cards[1]!.card, 6667)] }, over] });
assert.deepEqual(shown(), [`${names[0]} 33%`, `${names[1]} 67%`]);

// a rule has put another mix over the player's
p = await up({ days: [{ ...day, running: "n" }] });
assert.deepEqual([texts(p, ".th-head .th-mix .th-name"), texts(p, ".th-head .hands-then")], [["Night"], ["then Main"]]);
assert.equal(segs().length, 1, "the split is what runs");

// more is spoken for than there is day
const claim = (share: number, fails: boolean) => ({ source: "e", name: "The roof", share, fails });
p = await up({ bar: { claims: [claim(9000, false), claim(2000, true)], hands: null, idle: 0, empty: [] } });
assert.deepEqual(texts(p, ".th-head .day-over"), ["10% over. The roof won't get done."]);
p = await up({ bar: { claims: [claim(9000, false)], hands: null, idle: 0, empty: [] } });
assert.deepEqual(texts(p, ".th-head .day-over"), []);

// a part that nothing can take now is empty, and how much is idle is said (SC43)
const [first, second] = main.parts.map((x) => x.card) as [string, string];
const idling = (idle: number, ...empty: string[]): Partial<Wire["View"]> => ({ bar: { claims: [], hands: null, idle, empty } });
p = await up(idling(5960, first));
assert.deepEqual([segs(), texts(p, ".th-head .hands-idle")], [["hue-0 empty", "hue-1"], ["idle 60%"]]);
p = await up(idling(1000));
assert.deepEqual([segs(), texts(p, ".th-head .hands-idle")], [["hue-0", "hue-1"], []], "what the mix itself leaves");
p = await up({ ...idling(10_000, first, second), mixes: [{ ...over, parts: [{ kind: "mix", mix: "m", share: 5000 }, part(second, 5000)] }, main], days: [{ ...day, running: "n" }] });
assert.deepEqual(segs(), ["hue-0 empty", "hue-1 empty"], "a mix in it with nothing to do");

// no mix yet: a new one left unsaved shows its parts as chips
p = await up({ mixes: [], days: [{ ...day, active: null, running: null }] });
assert.deepEqual([texts(p, ".th-head .first .offer-both"), shown(), texts(p, ".th-head .th-edit"), texts(p, ".th-head .th-mix")], [["New mix"], [], [], []]);
press(all(p, ".th-head .first")[0]!);
const added = [0, 1].map(() => {
  press(all(p, "button").find((b) => b.textContent === "Add")!);
  const tile = all(p, ".mix-tile")[0]!;
  press(tile);
  return tile.querySelector(".tile-name")!.textContent;
});
press(all(p, "button").find((b) => b.textContent === "\u2039")!);
assert.deepEqual(shown(), added, "its parts by name, with no percent");
assert.deepEqual([texts(p, ".th-head .hands-draft"), texts(p, ".th-head .offer-both")], [["Not saved yet"], ["New mix"]]);
