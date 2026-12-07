// A card's cost rows (ui/cards/cardneeds.ts): what is needed first, what there is only while short ("have", marked), a
// resume level (Need.resume) as where the card starts again, and a staged card (Card.cap above 1) headed "each stage"
// with the stages left, per panel of the card.
import { install } from "../../../fake-dom";
import { testContext } from "../../../context";
import { Q, fixtureContent } from "../../../../fixtures/content";
import { fixtureStep } from "../../../../fixtures/steps";
import type { Card, Need, View } from "../../../../src/api/types";
import { Catalog } from "../../../../src/game/page/catalog";
import { CardNeeds } from "../../../../src/ui/cards/cardneeds";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const base = fixtureStep("mid", 100).view;
const catalog = new Catalog(fixtureContent);
const need = (store: string, quantity: number, have: number, resume = false): Need =>
  ({ store, quantity: quantity * Q, segment: { start: 0, start_value: have * Q, rate: 0, limit: null }, gate: null, makers: [], spent: false, resume });
const blocker = { condition: { kind: "at_least" as const, watched: { kind: "store_value" as const, store: "wood" }, value: Q, release: Q, value_of_cap: false, release_of_cap: false }, ready_at: null };

function face(needs: Need[], over: Partial<Card> = {}): HTMLElement[] {
  const card: Card = { ...base.cards[0]!, card: "stool", blocker, run: null, needs, ...over };
  const view: View = { ...base, cards: [card], completed: [] };
  const part = new CardNeeds(testContext(undefined, catalog).ctx, "stool");
  part.draw(card, view, false);
  part.tick(card, view, 100);
  return Array.from(part.root.querySelectorAll<HTMLElement>(".card-need")).filter((n) => !n.hidden);
}
const words = (rows: HTMLElement[]): string[] => rows.map((r) => r.textContent ?? "");

expect("short: the need first, then what there is", words(face([need("wood", 3, 1)])), ["Dead wood 3 · have 1"]);
expect("short: only the have number is marked", face([need("wood", 3, 1)])[0]?.querySelector(".need-have")?.textContent, "1");
expect("met: the need alone", words(face([need("wood", 3, 5)], { blocker: null })), ["Dead wood 3"]);
expect("a resume level reads as where it starts again, not a cost", words(face([need("wood", 18, 4, true)])), ["Dead wood starts again at 18 · have 4"]);

const staged = face([need("wood", 3, 5)], { blocker: null, cap: 4, completions: 1 });
expect("a staged card says its needs are per stage and how many stages are left", words(staged), ["Each stage · 3 to go", "Dead wood 3"]);
expect("a card with no cap has no stage line", words(face([need("wood", 3, 5)], { blocker: null, cap: null })), ["Dead wood 3"]);
expect("a staged card with every stage done has none", words(face([need("wood", 3, 5)], { blocker: null, cap: 4, completions: 4 })), ["Dead wood 3"]);

const named = new Catalog({ ...fixtureContent, card_infos: fixtureContent.card_infos.map((c) => (c.card === "stool" ? { ...c, stage_key: "card.stool.stage" } : c)), text_entries: [...fixtureContent.text_entries, { key: "card.stool.stage", text: "part" }] });
function stagedWords(c: Catalog): string[] {
  const card: Card = { ...base.cards[0]!, card: "stool", blocker: null, run: null, needs: [need("wood", 3, 5)], cap: 4, completions: 1 };
  const view: View = { ...base, cards: [card], completed: [] };
  const part = new CardNeeds(testContext(undefined, c).ctx, "stool");
  part.draw(card, view, false);
  part.tick(card, view, 100);
  return words(Array.from(part.root.querySelectorAll<HTMLElement>(".card-need")).filter((n) => !n.hidden));
}
expect("a card's stage noun heads its needs in place of 'stage'", stagedWords(named), ["Each part · 3 to go", "Dead wood 3"]);
