// A card an open dilemma holds (Card.held_by; contract/cards/offers.txt, "OFFERS") names the ask it waits on on its face, quiet, not
// short, beside any other need; it has no row once held_by is null, and the row is the same words for every card.
import { install } from "../../../fake-dom";
import { testContext } from "../../../context";
import { Q, fixtureContent } from "../../../../fixtures/content";
import { fixtureStep } from "../../../../fixtures/steps";
import type { Card, View } from "../../../../src/api/types";
import { Catalog } from "../../../../src/game/page/catalog";
import { CardNeeds } from "../../../../src/ui/cards/cardneeds";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const base = fixtureStep("mid", 100).view;
const wood = { store: "wood", quantity: 3 * Q, segment: { start: 0, start_value: 5 * Q, rate: 0, limit: null }, gate: null, makers: [], spent: false, resume: false };
const gather: Card = { ...base.cards[0]!, card: "gather", blocker: null, run: null, by: null, held_by: "ask", needs: [] };

function face(card: Card): { text: string; short: boolean; rootShown: boolean } {
  const view: View = { ...base, cards: [card], completed: [] };
  const needs = new CardNeeds(testContext(undefined, new Catalog(fixtureContent)).ctx, card.card);
  needs.draw(card, view, false);
  needs.tick(card, view, 100);
  const row = needs.root.querySelector<HTMLElement>(".card-need.waits");
  return { text: row !== null && !row.hidden ? row.textContent ?? "" : "", short: row?.classList.contains("short") ?? false, rootShown: !needs.root.hidden };
}

expect("a held card names the ask it waits on", face(gather), { text: "Waits on your answer: [fixture] A question with two answers: which one?", short: false, rootShown: true });
expect("beside its store needs", face({ ...gather, needs: [wood] }).text, "Waits on your answer: [fixture] A question with two answers: which one?");
expect("a card nothing holds draws no such row", face({ ...gather, held_by: null }).text, "");
expect("and draws no face at all", face({ ...gather, held_by: null }).rootShown, false);
expect("the row goes once the ask is answered", (() => {
  const needs = new CardNeeds(testContext(undefined, new Catalog(fixtureContent)).ctx, "gather");
  needs.draw(gather, { ...base, cards: [gather], completed: [] }, false);
  const freed = { ...gather, held_by: null };
  needs.draw(freed, { ...base, cards: [freed], completed: [] }, false);
  const row = needs.root.querySelector<HTMLElement>(".card-need.waits");
  return row === null || row.hidden;
})(), true);
