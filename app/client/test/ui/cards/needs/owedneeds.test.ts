// A card's inputs are paid as its work is done, so one part-way through a completion (a build the hands left when a store ran
// dry, waiting in Next) reads its needs against what it still owes, not against stock it already spent: no "none left" on
// an input that is paid. The same card at the start of a completion reads whole.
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
const catalog = new Catalog(fixtureContent);
const shelterInput = catalog.cards.get("shelter")?.inputs.find((i) => i.store === "wood")?.quantity ?? 0;
if (shelterInput <= 0) throw new Error("the fixture's shelter takes no wood");

/** shelter's wood row with `held` wood items in the store (a spent store), `done` of the completion's work behind it. */
function row(held: number, done: number): { text: string; short: boolean } {
  const need = { store: "wood", quantity: shelterInput, segment: { start: 0, start_value: held, rate: 0, limit: null }, gate: null, makers: [], spent: true, resume: false };
  const card: Card = { ...base.cards[0]!, card: "shelter", run: null, by: null, blocker: { condition: { kind: "at_least", watched: { kind: "store_value", store: "wood" }, value: shelterInput, release: shelterInput, value_of_cap: false, release_of_cap: false }, ready_at: null },
    bar: { start: 0, start_value: Math.round(done * 1000), rate: 0, limit: null }, bar_total: 1000, needs: [need] };
  const view: View = { ...base, cards: [card], completed: [] };
  const needs = new CardNeeds(testContext(undefined, catalog).ctx, "shelter");
  needs.draw(card, view, false);
  needs.tick(card, view, 100);
  const node = needs.root.querySelector<HTMLElement>(".card-need");
  return { text: node?.textContent ?? "", short: node?.classList.contains("short") ?? false };
}

const half = shelterInput / 2;
const unpaid = row(half, 0);
expect("at the start of a completion, half the input in stock is short and spent", [unpaid.short, unpaid.text.includes("none left")], [true, true]);
const paid = row(half, 0.5);
expect("half-way, the half in stock is all it owes: not short", paid.short, false);
expect("and not marked spent", paid.text.includes("none left"), false);
expect("it reads against the rest it owes", paid.text.endsWith(` ${Math.ceil(half / Q)}`), true);
const short = row(half / 2, 0.5);
expect("half-way with less than the rest in stock: still short and spent", [short.short, short.text.includes("none left")], [true, true]);
console.log("owedneeds ok");
