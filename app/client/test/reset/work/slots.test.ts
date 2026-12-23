// SC22: while the player stays on the work page no card on it changes group or order; the groups are made afresh when it is opened or
// come back to; a card comes or goes only with no finger down and 1.5 seconds after the last press.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, type Page } from "../page";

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
