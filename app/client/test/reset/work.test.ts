// The work page: its groups and marks (SC22), closed and open cards (SC23, SC25, SC26), standing cards (SC24), a full store (SC43),
// what is reported as looked at, and one tap with its refusal.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { span } from "../../src/reset/shell/clock";
import { whyNot } from "../../src/reset/shell/refusal";
import type { ScreenContext } from "../../src/reset/shell/screen";
import { workersOf } from "../../src/reset/work/facts";
import type { FakeEl } from "../fake-dom";
import { changed, openSheetOf, page, payload, wait, watching, type Page } from "./page";

const head = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!;
/** Its sheet if that is open, and its tile if not. */
const card = (p: Page, id: string): FakeEl => (head(p, id).getAttribute("aria-expanded") === "true" ? openSheetOf(p) : head(p, id).closest(".work-card")!);
const groups = (p: Page): number[] => p.root.querySelectorAll(".work-group").filter((g) => !g.classList.contains("every_day")).map((g) => (g.hidden ? 0 : g.querySelectorAll(".work-card").length));
const tab = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === id)!;

// one new card among thirty, last from the server: first on the page, and the only one marked
let p = await page(["one_new_card"]);
assert.equal(p.root.querySelector(".card-more")!.dataset["card"], "c30");
assert.equal(p.root.querySelectorAll(".marked").length, 1);
assert.deepEqual(p.root.querySelectorAll(".work-page .new-dot .heard-only").map((n) => n.textContent), ["New"]);
assert.ok(tab(p, "work").textContent.startsWith("Tasks1"));

p = await page(["thirty_cards"]);
assert.deepEqual(groups(p), [2, 26]);
assert.equal(p.root.querySelectorAll(".card-more").some((h) => h.dataset["card"] === "c28"), false, "a standing card is on its place's page");
assert.deepEqual(p.root.querySelectorAll(".to-place").map((n) => n.textContent), ["The mill at Farthing Bottom Work that goes on here: 2"]);
const fact = (id: string): string => `${card(p, id).querySelector(".card-needs")!.textContent}|${card(p, id).querySelector(".card-foot")!.textContent}`;
assert.deepEqual(["c01", "c04", "c09", "c14", "c15", "c20"].map(fact), [
  "red paint 2 / 6Changed rope now 45 →  after 43 Four painters, and there are three. A dry day. Can go on now |6h",
  "red paint now 41 →  after 35 |6h",
  "red paint now 41 →  after 35 |Back in 24h",
  "sheets of hand-pressed blotting paper 0 / 12 red paint now 41 →  after 35 |6h",
  "|6h",
  "red paint now 41 →  after 35 |6h",
]);
assert.equal(card(p, "c01").querySelector(".card-count")!.textContent, "2 / 5New stage");

// one under way with nobody on it says so in its details and not on its row (rulings 461, 628)
const nobody = "Nobody is working on this.";
const foot = (id: string): string => card(p, id).querySelector(".card-foot")!.textContent;
assert.equal(foot("c08"), "");
assert.ok(!card(p, "c08").querySelector(".card-tap")!.textContent.includes(nobody));
head(p, "c08").click();
assert.ok(card(p, "c08").querySelectorAll(".when").some((n) => n.textContent === nobody));
head(p, "c08").click();

// an open card: the stages in order, what the next waits for, both prices, the waste
assert.equal(card(p, "c01").querySelector(".job-stage"), null);
head(p, "c01").click();
assert.equal(card(p, "c01").querySelectorAll("li.job-stage").length, 5);
assert.equal(card(p, "c01").querySelector(".stage"), null, "`stage` is the frame's column, whose css clips whatever else goes by it");
assert.deepEqual(card(p, "c01").querySelectorAll(".stage-top").map((n) => n.textContent), ["1Built", "2Built", "3NextNew stageCan go on now", "4", "5"]);
assert.deepEqual(card(p, "c01").querySelectorAll(".waits").map((n) => n.textContent), ["Four painters, and there are three.", "A dry day."]);
assert.deepEqual(card(p, "c01").querySelectorAll(".price-n").map((n) => n.textContent), ["2 / 6", "now 45 →  after 43", ""], "short, paid, and what it gives, of which nobody is sure how much");
assert.equal(card(p, "c01").querySelector(".price-title")!.textContent, "Changed");
head(p, "c20").click();
assert.deepEqual(card(p, "c20").querySelectorAll(".price-both").map((n) => n.textContent), ["Now 6 red paint", "Then 9 red paint"]);
head(p, "c04").click();
assert.ok(card(p, "c04").textContent.includes("1.6 marbles an hour wasted"));
// one that takes nothing has no price, but the row of the store it fills
p.held.take(changed(p.held.latest!, (v) => ({ ...v, cards: v.cards.map((c) => (c.card === "c04" ? { ...c, price: [], work: 0, price_if_tapped: null, stages: [] } : c)) })));
await wait();
assert.deepEqual(card(p, "c04").querySelectorAll(".price-title, .price-name").map((n) => n.textContent), ["marbles"]);

// opened is looked at, at once; the mark stays while the player is on the page, and one that was only seen is told on leaving
assert.deepEqual(p.server.looked, ["c01"]);
assert.deepEqual(groups(p), [2, 26]);
watching.at(-1)!.sees(head(p, "c00"));
watching.at(-1)!.sees(head(p, "c02"));
assert.deepEqual(p.server.looked, ["c01"]);
tab(p, "town").click();
assert.deepEqual(p.server.looked, ["c01", "c00"], "only news is told");
assert.ok(p.root.querySelector(".place-page"));
tab(p, "work").click();
assert.equal(p.root.querySelectorAll(".marked").length, 0);
assert.equal(groups(p)[0], 0);
assert.equal(tab(p, "work").textContent, "Tasks");

// what is short is the first store that hasn't enough, by all of it where nobody has counted, and never by 0
const priced = async (...have: (number | null)[]): Promise<string[]> => {
  const shown = payload<Wire["Shown"]>("thirty_cards");
  const c = shown.view.cards.find((x) => x.card === "c01")!;
  Object.assign(c, { changes: [], matters: "short", price: have.map((units, i) => ({ ...c.price[0]!, name: `thing ${i}`, need_units: 18 * 3_600_000, have_units: units })) });
  p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(shown); });
  head(p, "c01").click();
  return [...head(p, "c01").closest(".work-card")!.querySelectorAll(".card-need").filter((n) => n.classList.contains("short") && !n.classList.contains("step")).map((n) => n.textContent), ...card(p, "c01").querySelectorAll(".price-n").map((n) => n.textContent)];
};
assert.deepEqual(await priced(18.1 * 3_600_000, null), ["thing 1 18", "now 41 →  after 23", "18", ""]);
assert.deepEqual(await priced(17.99 * 3_600_000), ["thing 0 17 / 18", "17 / 18", ""]);

// one tap: what is sent, and why not, at the card
p = await page(["thirty_cards", "refused/short"]);
head(p, "c10").click();
card(p, "c10").querySelector(".card-start")!.querySelector(".main-button")!.click();
await wait();
assert.deepEqual(p.server.asked, [{ after: 312, action: { kind: "send", card: "c10", person_ids: [] } }]);
assert.equal(card(p, "c10").querySelector(".card-start")!.querySelector(".refused")!.textContent, "Not enough red paint: 7 more needed. Not enough rope: 2 more needed.");
head(p, "c20").click();
assert.equal(card(p, "c20").querySelector(".card-start")!.hidden, true, "a card that needs people has no start of its own");
head(p, "c05").click();
assert.equal(card(p, "c05").querySelector(".card-start")!.querySelector(".quiet-button")!.textContent, "Stop");

// no answer came: said at the card, nothing sent again by itself, and one press tries it again
let down = true;
p = await page(["thirty_cards"], (s) => { const act = s.act; s.act = (r) => (down ? Promise.reject(new Error("offline")) : act(r)); });
head(p, "c10").click();
const start = (): FakeEl => card(p, "c10").querySelector(".card-start")!.querySelector(".main-button")!;
const said = (): string => card(p, "c10").querySelector(".card-start")!.querySelector(".refused")!.textContent;
start().click();
await wait();
assert.equal(said(), "The game didn't answer. What you did may not have been saved.");
assert.equal(start().textContent, "Try again");
down = false;
await wait(80);
assert.equal(p.server.asked.length, 0, "sent again by itself");
start().click();
await wait();
assert.equal(p.server.asked.length, 1);
assert.deepEqual([said(), start().textContent], ["", "Start"]);

// the save had moved on; refused with nothing to say for it
const view0 = payload<Wire["Shown"]>("thirty_cards").view;
p = await page(["thirty_cards"], (s) => { s.act = () => Promise.resolve({ kind: "refused", why: "stale", blocked: null, cannot_go: [], view: { ...view0, actions: 313 } }); });
head(p, "c10").click();
start().click();
await wait();
assert.ok(said().startsWith("Something changed before that went through"), said());
p = await page(["thirty_cards"], (s) => { s.act = () => Promise.resolve({ kind: "refused", why: "gone", blocked: null, cannot_go: [], view: null }); });
head(p, "c10").click();
start().click();
await wait();
assert.equal(said(), "That can't be done now.");

// who works on it, through a mix inside a mix, and one that holds itself
const { view } = payload<Wire["Shown"]>("thirty_cards");
const mix = (id: string, parts: Wire["Mix"]["parts"]): Wire["Mix"] => ({ mix: id, name: id, retired: null, parts });
const nested = { ...view, mixes: [mix("m1", [{ kind: "mix", mix: "m2", share: 1 }]), mix("m2", [{ kind: "mix", mix: "m1", share: 1 }, { kind: "card", card: "c07", share: 1, name: "c07", finished: false }])] };
assert.deepEqual(workersOf(nested, "c07").map((t) => t.name), ["You"]);
assert.deepEqual(workersOf(nested, "c08"), []);
const them = { ...view.days[0]!, owner: "them", name: "Them", active: null, running: null, job: "c08", rule_on: 0 };
assert.deepEqual(workersOf({ ...nested, days: [view.days[0]!, them] }, "c08").map((t) => t.name), ["Them"], "by a rule of theirs that names it");

assert.deepEqual([0, 90, 3599, 5400, 86_400, 172_800].map(span), ["1s", "2 minutes", "1 hour", "2 hours", "24 hours", "2 days"]);

// refused, what is short is rounded up as on the button; and under a button that now says why, only what it doesn't say
const UNIT = 3_600_000;
const scant: Wire["Block"] = { reason: null, unmet: ["One."], halves: [], short: [{ store: "s01", name: "red paint", one: null, units: 0.04 * UNIT }], waits_for: [], unfelt: null };
for (const [more, under] of [[[], ""], [["Two."], "Two."]] as const) {
  p = await page(["thirty_cards"], (s) => {
    s.act = () => Promise.resolve({ kind: "refused", why: "greyed", blocked: { ...scant, unmet: [...scant.unmet, ...more] }, cannot_go: [],
      view: { ...view0, actions: 313, cards: view0.cards.map((c) => (c.card === "c10" ? { ...c, blocked: scant, one_tap: null } : c)) } });
  });
  head(p, "c10").click();
  start().click();
  await wait(80);
  assert.deepEqual(card(p, "c10").querySelector(".card-start")!.querySelectorAll(".tap-why").map((line) => line.textContent), ["One.", "Not enough red paint: 1 more needed"]);
  assert.equal(said(), under);
}
p = await page(["thirty_cards"], (s) => {
  s.act = () => Promise.resolve({ kind: "refused", why: "greyed", blocked: scant, cannot_go: [], view: null });
});
head(p, "c10").click();
start().click();
await wait(80);
assert.equal(said(), "One. Not enough red paint: 1 more needed.");

// a card whose tap would be refused: its button says why, can be reached, and sends nothing; then the same card with nothing in the way
const button = (q: Page, id: string): FakeEl => { head(q, id).click(); return card(q, id).querySelector(".card-start > button")!; };
p = await page(["first_day"], (server) => {
  const open = server.open, act = server.act;
  let free = false;
  const unblocked = (c: Wire["Card"]): Wire["Card"] => (c.card === "c02" ? { ...c, blocked: null, one_tap: "start" } : c);
  const freed = <T extends object>(got: T): T => (free ? changed(got, (v) => ({ ...v, cards: v.cards.map(unblocked) })) : got);
  server.act = async (request) => { free = true; return freed(await act(request)); };
  server.open = async () => freed(await open());
});
const short = button(p, "c02");
assert.deepEqual(["c02", "c03"].map((id) => button(p, id).textContent), ["Not enough red paint: 4 more needed", "Ladder level 3 · have 1 Mend the quay ×2 · have 0"]);
assert.deepEqual(button(p, "c03").querySelectorAll(".tap-why").map((line) => line.textContent), ["Ladder level 3 · have 1", "Mend the quay ×2 · have 0"]);
// the same lines when the tap is asked for and refused
assert.equal(whyNot({} as ScreenContext, { kind: "refused", why: "greyed", blocked: { reason: null, unmet: ["One.", "Two."], halves: [], short: [], waits_for: [], unfelt: null }, cannot_go: [], view: null }), "One. Two.");
assert.ok(!short.hidden && !card(p, "c02").querySelector(".card-start")!.hidden);
assert.equal(short.getAttribute("aria-disabled"), "true");
assert.equal(short.getAttribute("disabled"), null, "a disabled button can't be reached or read");
short.click();
button(p, "c03").click();
await wait(20);
assert.deepEqual(p.server.asked, []);
button(p, "c01").click();
await wait(80);
assert.equal(button(p, "c02"), short, "the same node, so what has focus keeps it");
assert.equal(short.textContent, "Start");
assert.equal(short.getAttribute("aria-disabled"), null);
short.click();
await wait(20);
assert.deepEqual(p.server.asked.map((r) => r.action), ["c01", "c02"].map((id) => ({ kind: "send", card: id, person_ids: [] })));

// it says there is nothing to do only when no card is on it and no place on it has work that goes on
const says = async (keep: (card: Wire["View"]["cards"][number]) => boolean): Promise<[boolean, number]> => {
  const here = await page(["thirty_cards"], (s) => {
    const { open } = s;
    s.open = async () => changed(await open.call(s), (v) => ({ ...v, cards: v.cards.filter(keep) }));
  });
  return [here.root.querySelector(".work-empty")!.textContent !== "", here.root.querySelectorAll(".to-place").length];
};

assert.deepEqual(await says(() => false), [true, 0]);
assert.deepEqual(await says((c) => c.group === null && c.at_place !== null), [false, 1]);
assert.deepEqual(await says(() => true), [false, 1]);
