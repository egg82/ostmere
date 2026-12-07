// A card a finished card unlocks (look_around finishing unlocks search_coat) is drawn by the same update that carries the
// finish, in the finished card's slot and not held back: the next live view needs no reload to show it.
import { install } from "../../../fake-dom";
import { testContext } from "../../../context";
import { fixtureStep } from "../../../../fixtures/steps";
import type { Card, View } from "../../../../src/api/types";
import { NewMarks } from "../../../../src/game/lessons/marks";
import { Cards } from "../../../../src/ui/cards/cards";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const AT = 100;
const base = fixtureStep("restrule", AT).view;
const card = (id: string, completions: number): Card => ({
  card: id, completions, cap: 1, bar: { start: AT, start_value: 0, rate: 0, limit: null }, bar_total: 20, by: null,
  completes_at: null, share_bp: 0, run: null, blocker: null, cuts_in: false, spent_store: null, full_store: null, held_by: null, gained: [], crew: null, tap_s: 20, speed: 1, needs: [],
});
const only = (cards: Card[], completed: Card[] = []): View => ({ ...base, cards, completed: completed.map((c) => ({ card: c.card, completions: c.completions })) });

const { ctx } = testContext();
const cards = new Cards(ctx, new NewMarks());
document.body.replaceChildren(cards.root);
const before = only([card("larder", 0)]);
cards.update(before, null);
cards.update(only([card("lean_to", 0)], [card("larder", 1)]), before);   // the finish and what it unlocks, in one view
const rows = Array.from(cards.root.querySelectorAll(".card"));
const fresh = rows.filter((n) => !n.classList.contains("done"));
expect("the unlocked card is drawn", fresh.length, 1);
expect("and not held back for a later reveal", fresh.map((n) => n.classList.contains("held") || (n.parentElement?.classList.contains("held") ?? false)), [false]);
