// Open one-offs first in Hands (docs/design/opening-screen/asks-and-cards.md, "Cards"): a card with a cap of 1 that is ready
// and not done leads its group marked "not done yet"; the others keep their order; a blocked one waits where it is, and a
// finger on the page moves nothing.
import { FakeEvent, fakeDocument, install } from "../../../fake-dom";
import { testContext } from "../../../context";
import { fixtureStep } from "../../../../fixtures/steps";
import type { Card, View } from "../../../../src/api/types";
import { NewMarks } from "../../../../src/game/lessons/marks";
import { openOneOff } from "../../../../src/game/hands/oneoffs";
import { Cards } from "../../../../src/ui/cards/cards";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const start = fixtureStep("start", 100).view;
const base = start.cards[0];
if (!base) throw new Error("the fixture's start should hold a card");
const card = (id: string, over: Partial<Card> = {}): Card => ({ ...base, card: id, cap: null, completions: 0, blocker: null, by: null, ...over });
const blocker = card("x", { blocker: { condition: { kind: "at_least", watched: { kind: "store_value", store: "stone" }, value: 12, release: 12, value_of_cap: false, release_of_cap: false }, ready_at: 400 } }).blocker;

const ids = (root: HTMLElement): string[] => Array.from(root.querySelectorAll<HTMLElement>(".card"), (n) => n.dataset["card"] ?? "");

function drawn(view: View, cards = new Cards(testContext().ctx, new NewMarks())): { cards: Cards; order: string[]; counts: string[] } {
  document.body.replaceChildren(cards.root);
  cards.update(view, null);
  return {
    cards,
    order: ids(cards.root),
    counts: Array.from(cards.root.querySelectorAll(".card-count"), (n) => n.textContent ?? ""),
  };
}
const view = (...c: Card[]): View => ({ ...start, cards: c });

expect("open: cap 1, undone, ready", openOneOff(card("a", { cap: 1 })), true);
expect("done is not open", openOneOff(card("a", { cap: 1, completions: 1 })), false);
expect("blocked is not open", openOneOff(card("a", { cap: 1, blocker })), false);
expect("a repeatable is not open", openOneOff(card("a")), false);
expect("a cap of 3 is not open", openOneOff(card("a", { cap: 3 })), false);

const mixed = drawn(view(card("r1"), card("r2"), card("once", { cap: 1 }), card("r3"), card("later", { cap: 1, blocker }), card("twice", { cap: 1 })));
expect("open one-offs lead, the rest keep their order", mixed.order, ["once", "twice", "r1", "r2", "r3", "later"]);
expect("the mark on the open ones alone", mixed.counts, ["not done yet", "not done yet", "", "", "", "0/1"]);

const ready = drawn(view(card("r1"), card("later", { cap: 1, blocker })));
expect("a blocked one-off waits in its slot", ready.order, ["r1", "later"]);
ready.cards.update(view(card("r1"), card("later", { cap: 1 })), view(card("r1"), card("later", { cap: 1, blocker })));
expect("once ready it moves up", ids(ready.cards.root), ["later", "r1"]);

const held = drawn(view(card("r1"), card("later", { cap: 1, blocker })));
fakeDocument.fire(new FakeEvent("pointerdown"), true);
held.cards.update(view(card("r1"), card("later", { cap: 1 })), null);
expect("a finger down: nothing moves", ids(held.cards.root), ["r1", "later"]);
