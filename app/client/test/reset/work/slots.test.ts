// SC22: while the player stays on the work page no card on it changes group or order; the groups are made afresh when it is opened or
// come back to; a card comes or goes only with no finger down and 1.5 seconds after the last press.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, wait, type Page } from "../page";

type Card = Wire["Card"];
const groups = (p: Page): string[][] => p.root.querySelectorAll(".work-group")
  .map((g) => (g.hidden ? [] : g.querySelectorAll(".card-head").map((h) => h.dataset["card"]!)));
const card = (p: Page, id: string) => p.root.querySelectorAll(".card-head").find((h) => h.dataset["card"] === id)!.closest(".work-card")!;
const counts = (p: Page): string[] => p.root.querySelectorAll(".work-group").filter((g) => !g.hidden).map((g) => g.querySelector(".group-n")!.textContent);
const tab = (p: Page, id: string) => p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === id)!;

const base = payload<Wire["Shown"]>("thirty_cards").view;
/** The server's next view, with these cards. */
const send = (p: Page, cards: Card[], more: Partial<Wire["View"]> = {}): void => { p.held.take({ kind: "view", view: { ...base, ...more, cards } }); };
const set = (cards: Card[], id: string, to: Partial<Card>): Card[] => cards.map((c) => (c.card === id ? { ...c, ...to } : c));

let p = await page(["thirty_cards"]);
const first = groups(p);
const [under, could] = [first[1]!, first[2]!];

// a need met, a job started and a job ended, all with the page open: every card stands where it stood
let cards = set(base.cards, could[3]!, { group: "changed", changes: ["need_met"] });
cards = set(cards, could[4]!, { group: "under_way" });
cards = set(cards, under[2]!, { group: "could_start" });
cards = [...cards].reverse();   // and the server's order is another
send(p, cards, { ended: [{ card: under[3]!, name: "a job", result: null, lines: [], hurts: [] } as unknown as Wire["Ended"]] });
assert.deepEqual(groups(p), first, "no card changes group or order while the page stays open");
assert.ok(card(p, could[3]!).textContent.includes("Can go on now"), "what changed is marked where the card stands");
assert.deepEqual(counts(p), first.map((g) => String(g.length)));

// come back to: from another tab, a page over it, the browser put away
const met = set(base.cards, could[3]!, { group: "changed", changes: ["need_met"] });
const want = (): string[][] => [met.filter((c) => c.group === "changed").map((c) => c.card), under, could.filter((id) => id !== could[3])];

p = await page(["thirty_cards"]);
send(p, met);
tab(p, "town").click();
tab(p, "work").click();
assert.deepEqual(groups(p), want(), "another tab and back opens the page afresh");

p = await page(["thirty_cards"]);
send(p, met);
assert.deepEqual(groups(p), first);
p.root.querySelectorAll(".card-place .link, .card-place button")[0]!.click();   // a place opened from a card's row, over the page
assert.ok(p.root.querySelector(".visit-page"), "a page is over the work page");
p.root.querySelector(".visit-page .foot-bar .quiet-button")!.click();
await wait(20);
assert.deepEqual(groups(p), want(), "another page and back opens it afresh");

// the browser put away: what the server says on the way back is what the groups are made from
const seen = (state: string): void => { Object.assign(document, { visibilityState: state }); (document as unknown as { fire(e: { type: string }, capture: boolean): void }).fire({ type: "visibilitychange" }, false); };
p = await page(["thirty_cards"]);
seen("hidden");
p.server.open = () => new Promise(() => undefined);
seen("visible");
send(p, met);
assert.deepEqual(groups(p), want(), "the browser put away and back opens it afresh");
send(p, set(met, could[5]!, { group: "changed", changes: ["need_met"] }));
assert.deepEqual(groups(p), want(), "and holds them again from there");

// a day opened over the tab, and the town as it was while the server works through the time away
p = await page(["thirty_cards"]);
p.root.querySelector(".to-day")!.click();
assert.ok(p.root.querySelector(".mix-page"), "a day is over the tab");
send(p, met);
p.root.querySelectorAll(".mix-page button").find((b) => b.textContent === "\u2039")!.click();
await wait(20);
assert.equal(p.root.querySelector(".mix-page"), null);
assert.deepEqual(groups(p), want(), "back from a day opens the page afresh");

p = await page(["thirty_cards"]);
p.held.take(payload<Wire["CatchingUp"]>("catching_up"));
send(p, met);
assert.deepEqual(groups(p), want(), "a new visit after time away opens it afresh");
