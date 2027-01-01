// SC22: while the player stays on the work page no card on it changes group or order; the groups are made afresh when it is opened or
// come back to; a card comes or goes only with no finger down and 1.5 seconds after the last press.
import assert from "node:assert/strict";
import { BRIEF_MS } from "../../../src/reset/shell/asitwas";
import type { Wire } from "../../../src/api/reset";
import { Slots } from "../../../src/reset/work/slots";
import { fakeDocument, FakeEvent } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type Card = Wire["Card"];
const groups = (p: Page): string[][] => p.root.querySelectorAll(".work-group").filter((g) => !g.classList.contains("every_day"))
  .map((g) => (g.hidden ? [] : g.querySelectorAll(".card-more").map((h) => h.dataset["card"]!)));
const card = (p: Page, id: string) => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!.closest(".work-card")!;
const counts = (p: Page): string[] => p.root.querySelectorAll(".work-group").filter((g) => !g.hidden && !g.classList.contains("every_day")).map((g) => g.querySelector(".group-n")!.textContent);
const tab = (p: Page, id: string) => p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === id)!;

const base = payload<Wire["Shown"]>("thirty_cards").view;
/** The server's next view, with these cards. */
const send = (p: Page, cards: Card[], more: Partial<Wire["View"]> = {}): void => { p.held.take({ kind: "view", view: { ...base, ...more, cards } }); };
const set = (cards: Card[], id: string, to: Partial<Card>): Card[] => cards.map((c) => (c.card === id ? { ...c, ...to } : c));

let p = await page(["thirty_cards"]);
const first = groups(p);
const under = first[1]!.filter((id) => base.cards.find((c) => c.card === id)!.group === "under_way"), could = first[1]!.filter((id) => !under.includes(id));
assert.deepEqual(first[1], [...under, ...could], "one group of projects, the begun first");

// a need met, a job started and a job ended, all with the page open: every card stands where it stood
let cards = set(base.cards, could[3]!, { group: "changed", changes: ["need_met"] });
cards = set(cards, could[4]!, { group: "under_way" });
cards = set(cards, under[2]!, { group: "could_start" });
cards = [...cards].reverse();   // and the server's order is another
send(p, cards, { ended: [{ card: under[3]!, name: "a job", result: null, lines: [], hurts: [], brought: [], left_undone: false, replaced: false, at: 0, unheard: false } as Wire["Ended"]] });
assert.deepEqual(groups(p), first, "no card changes group or order while the page stays open");
assert.ok(card(p, could[3]!).textContent.includes("Can go on now"), "what changed is marked where the card stands");
assert.deepEqual(counts(p), first.map((g) => String(g.length)));

// come back to: from another tab, a page over it, the browser put away
const met = set(base.cards, could[3]!, { group: "changed", changes: ["need_met"] });
const want = (): string[][] => [met.filter((c) => c.group === "changed").map((c) => c.card), [...under, ...could.filter((id) => id !== could[3])]];

p = await page(["thirty_cards"]);
send(p, met);
tab(p, "town").click();
tab(p, "work").click();
assert.deepEqual(groups(p), want(), "another tab and back opens the page afresh");

p = await page(["thirty_cards"]);
send(p, met);
assert.deepEqual(groups(p), first);
p.root.querySelectorAll(".card-place .link, .card-place button").find((b) => b.textContent !== base.town)!.click();   // a place opened from a card's row, over the page
assert.ok(p.root.querySelector(".visit-page"), "a page is over the work page");
p.root.querySelector(".visit-page .foot-bar .quiet-button")!.click();
await wait(20);
assert.deepEqual(groups(p), want(), "another page and back opens it afresh");

// the browser put away: what the server says on the way back is what the groups are made from
const seen = (state: string): void => { Object.assign(document, { visibilityState: state }); fakeDocument.fire(new FakeEvent("visibilitychange"), false); };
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
p.root.querySelector(".th-edit")!.click();
assert.ok(p.root.querySelector(".mix-page"), "a day is over the tab");
send(p, met);
p.root.querySelectorAll(".mix-page button").find((b) => b.textContent === "\u2039")!.click();
await wait(20);
assert.equal(p.root.querySelector(".mix-page"), null);
assert.deepEqual(groups(p), want(), "back from a day opens the page afresh");

p = await page(["thirty_cards"]);
p.held.take(payload<Wire["CatchingUp"]>("catching_up"));
await wait(BRIEF_MS + 50);
send(p, met);
assert.deepEqual(groups(p), want(), "a new visit after time away opens it afresh");

// one comes or goes only with no finger down and 1.5 seconds after the last press; what comes in the meantime comes in together
let ms = 0;
p = await page(["thirty_cards"], () => undefined, () => ms);
const timers: { f: () => void; ms: number }[] = [];
/** Each page has its own window, whose timers are then this list's. */
const timed = (): void => { Object.assign(window, { setTimeout: (f: () => void, after: number) => timers.push({ f, ms: after }), clearTimeout: () => undefined }); };
timed();
/** The clock goes on, and whatever was to be done 1.5 seconds or less from then is done. */
const pass = (by: number): void => { ms += by; for (const t of timers.splice(0)) if (t.ms <= 1500) t.f(); else timers.push(t); };
const finger = (type: string, on = ".tab"): void => { p.root.querySelector(on)!.dispatchEvent(new FakeEvent(type)); };
const tap = (on?: string): void => { finger("pointerdown", on); finger("pointerup", on); };
const news = (id: string): Card => ({ ...base.cards.find((c) => c.card === could[0])!, card: id, group: "changed", changes: ["first_shown"] });
const over = base.cards.filter((c) => c.card !== under[1]);
const came = [["n1", "n2", ...first[0]!], [...under.filter((id) => id !== under[1]), ...could]];

assert.ok(tab(p, "work").textContent.startsWith("Tasks2"));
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
assert.ok(tab(p, "work").textContent.startsWith("Tasks2"), "and so does the tab: what waits isn't counted");
assert.ok(card(p, under[1]!).classList.contains("over") && card(p, under[1]!).getAttribute("inert") === "", "one that is over can't be tapped");
pass(1);
assert.deepEqual(groups(p), came, "then they come in together, at the top, and the one that is over goes");
assert.ok(tab(p, "work").textContent.startsWith("Tasks4"));

// ruling 560: a press on blank page holds nothing back, and no card waits more than 8 seconds, however the player taps
p = await page(["thirty_cards"], () => undefined, () => ms);
timed();
tap(".work-page");
send(p, [...over, news("n1")]);
assert.deepEqual(groups(p)[0], ["n1", ...first[0]!], "a press on blank page: the card comes and the finished one goes at once");
assert.ok(!groups(p)[1]!.includes(under[1]!));

for (const down of [false, true]) {
  p = await page(["thirty_cards"], () => undefined, () => ms);
  timed();
  tap();
  send(p, [...over, news("n1")]);
  pass(50);   // the tap is over, and the page is told
  for (let n = 0; n < 19; n++) { pass(400); tap(); }
  assert.deepEqual(groups(p), first, "tapped every 0.4 s, it waits");
  if (down) finger("pointerdown");
  pass(400);
  if (down) {
    pass(1000);
    assert.deepEqual(groups(p), first, "nothing moves under a finger, overdue or not");
    finger("pointerup");
    pass(50);
  }
  assert.deepEqual(groups(p)[0], ["n1", ...first[0]!], "8 seconds is the longest a card waits");
  assert.ok(!groups(p)[1]!.includes(under[1]!), "and a finished one goes by the same rule");
}

// what changed while a scene covered the page is in place as the page comes back: the press that left the scene holds nothing
const scene = payload<Wire["Shown"]>("scene_day").view.scene;
const opened: Wire["View"]["opened"] = { open_parts: [], open_skills: [] };
p = await page(["thirty_cards"], () => undefined, () => ms);
send(p, base.cards, { opened });
const had = groups(p)[1]!;
assert.ok(!groups(p).flat().includes("n1"));
send(p, base.cards, { opened, scene });
assert.equal(p.root.querySelector(".work-page"), null, "a scene covers the page");
send(p, [...base.cards, news("n1")], { opened, scene });
for (let n = 0; n < 40 && !p.root.querySelector(".work-page"); n++) {
  tap(".scene-bar button");
  p.root.querySelectorAll(".scene-bar button").at(-1)!.click();
  send(p, [...base.cards, news("n1")], { opened, scene: null });
  await wait(20);
}
assert.deepEqual(groups(p)[1], ["n1", ...had], "in place when the page comes back: at the top, in the opening's one list");

// one that has gone to its place isn't over: it stands until the page is opened again
p = await page(["thirty_cards"]);
send(p, set(base.cards, could[2]!, { group: null }));
assert.deepEqual(groups(p), first);
tab(p, "town").click();
tab(p, "work").click();
assert.deepEqual(groups(p)[1], [...under, ...could.filter((id) => id !== could[2])]);

// a scrolled page: what is on screen stays where it is as one comes or goes
p = await page(["thirty_cards"]);
/** Lays the cards out 100 high in the order they are drawn, under the page's scroll. */
const lay = (): void => {
  p.root.querySelectorAll(".work-card").forEach((n) => {
    n.getBoundingClientRect = () => {
      const top = p.root.querySelectorAll(".work-card").indexOf(n) * 100 - window.scrollY;
      return { ...n.rect, top, bottom: top + 100 };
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
const first_in_view = p.root.querySelectorAll(".work-card").find((n) => n.getBoundingClientRect().bottom > 0)!.querySelector(".card-more")!.dataset["card"]!;
const ids = p.root.querySelectorAll(".card-more").map((h) => h.dataset["card"]!);
const holds = ids[ids.indexOf(first_in_view) + 1]!;
const stood = at(holds);
send(p, [...base.cards.filter((c) => c.card !== under[0] && c.card !== first_in_view), news("n1"), news("n2")]);
assert.equal(at(holds), stood);

// a block in the server's order: one that the server has no more, and still stands, keeps the place it had
const block = new Slots(["every_day"], ["every_day"]);
const wanted = (...ids: string[]) => new Map(ids.map((id) => [id, "every_day"] as const));
block.take(wanted("a", "b", "c"), true);
assert.deepEqual(block.take(wanted("a", "c", "d", "b"), true, new Set(["b"])).get("every_day"), ["a", "b", "c", "d"]);
