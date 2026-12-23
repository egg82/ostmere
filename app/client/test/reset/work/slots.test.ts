// SC22: while the player stays on the work page no card on it changes group or order; the groups are made afresh when it is opened or
// come back to; a card comes or goes only with no finger down and 1.5 seconds after the last press.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent } from "../../fake-dom";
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

// one comes or goes only with no finger down and 1.5 seconds after the last press; what comes in the meantime comes in together
let ms = 0;
p = await page(["thirty_cards"], () => undefined, () => ms);
const timers: { f: () => void; ms: number }[] = [];
Object.assign(window, { setTimeout: (f: () => void, after: number) => timers.push({ f, ms: after }), clearTimeout: () => undefined });
/** The clock goes on, and whatever was to be done 1.5 seconds or less from then is done. */
const pass = (by: number): void => { ms += by; for (const t of timers.splice(0)) if (t.ms <= 1500) t.f(); else timers.push(t); };
const finger = (type: string): void => { p.root.querySelector(".work-page")!.dispatchEvent(new FakeEvent(type)); };
const news = (id: string): Card => ({ ...base.cards.find((c) => c.card === could[0])!, card: id, group: "changed", changes: ["first_shown"] });
const over = base.cards.filter((c) => c.card !== under[1]);
const came = [["n1", "n2", ...first[0]!], under.filter((id) => id !== under[1]), could];

assert.ok(tab(p, "work").textContent.startsWith("Work2"));
finger("pointerdown");
send(p, [...over, news("n1")]);
assert.deepEqual(groups(p), first, "nothing comes or goes while a finger is down");
pass(5000);
assert.deepEqual(groups(p), first, "however long it is down");
finger("pointerup");
pass(1499);
send(p, [...over, news("n1"), news("n2")]);
assert.deepEqual(groups(p), first, "nor within 1.5 seconds of the press");
assert.deepEqual(counts(p), first.map((g) => String(g.length)), "a heading counts what stands under it");
assert.ok(tab(p, "work").textContent.startsWith("Work2"), "and so does the tab: what waits isn't counted");
assert.ok(card(p, under[1]!).classList.contains("over") && card(p, under[1]!).getAttribute("inert") === "", "one that is over can't be tapped");
pass(1);
assert.deepEqual(groups(p), came, "then they come in together, at the top, and the one that is over goes");
assert.ok(tab(p, "work").textContent.startsWith("Work4"));

// one that has gone to its place isn't over: it stands until the page is opened again
p = await page(["thirty_cards"]);
send(p, set(base.cards, could[2]!, { group: null }));
assert.deepEqual(groups(p), first);
tab(p, "town").click();
tab(p, "work").click();
assert.deepEqual(groups(p)[2], could.filter((id) => id !== could[2]));

// a scrolled page: what is on screen stays where it is as one comes or goes
p = await page(["thirty_cards"]);
/** Lays the cards out 100 high in the order they are drawn, under the page's scroll. */
const lay = (): void => {
  p.root.querySelectorAll(".work-card").forEach((n) => {
    n.getBoundingClientRect = () => {
      const top = p.root.querySelectorAll(".work-card").indexOf(n) * 100 - window.scrollY;
      return { top, bottom: top + 100 } as unknown as ReturnType<typeof n.getBoundingClientRect>;
    };
  });
};
let scrolled = 0;
Object.assign(window, { innerHeight: 740, scrollBy: (_x: number, by: number) => { scrolled += by; Object.assign(window, { scrollY: window.scrollY + by }); } });
/** How far down the screen the card stands. */
const at = (id: string): number => card(p, id).getBoundingClientRect().top;
lay();
Object.assign(window, { scrollY: 0 });
send(p, [...base.cards, news("n1")]);
assert.equal(scrolled, 0, "at the top of the page, what comes in is seen");
lay();
Object.assign(window, { scrollY: 1250 });
const seenAt = could[2]!;   // the first card in view
const before = at(seenAt);
send(p, [...base.cards, news("n1"), news("n2")]);
assert.equal(at(seenAt), before, "one that comes in above leaves the screen as it was");
lay();
const next = at(seenAt);
send(p, [...base.cards.filter((c) => c.card !== under[0]), news("n1"), news("n2")]);
assert.equal(at(seenAt), next, "and so does one that goes");
// the card in view is itself the one that goes: the one after it holds the screen
const first_in_view = p.root.querySelectorAll(".work-card").find((n) => n.getBoundingClientRect().bottom > 0)!.querySelector(".card-head")!.dataset["card"]!;
const ids = p.root.querySelectorAll(".card-head").map((h) => h.dataset["card"]!);
const holds = ids[ids.indexOf(first_in_view) + 1]!;
const stood = at(holds);
send(p, [...base.cards.filter((c) => c.card !== under[0] && c.card !== first_in_view), news("n1"), news("n2")]);
assert.equal(at(holds), stood);
