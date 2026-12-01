// What the Map page says about walking to a place (contract/town/map.txt, "MAP"): a line for each of the place's walks the
// view holds, in the place's order, with one whole walk's time at the card's speed, what it takes as its needs name it, and
// its odds: served once fought, unknown before, "no fight" for a card with none. A walk the view lacks has no line, and a
// card at speed 0 shows no time.
import { fixtureContent } from "../../../fixtures/content";
import { fightsStep } from "../../../fixtures/game/cards/fights";
import { Catalog } from "../../../src/game/page/catalog";
import { walkLines } from "../../../src/game/book/mapwalks";
import type { Place } from "../../../src/game/book/mapsheet";
import type { View } from "../../../src/api/types";

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const catalog = new Catalog(fixtureContent);
const place = (walks: string[]): Place =>
  ({ place: "pl", stamp: "village", east: 1, north: 1, reveal: { category: "feature", id: "pl" }, label_key: null, labelled_after: null, over: null, stamps: [], walks });
const step = fightsStep("fight", 100);
const hunt = step.view.cards.find((c) => c.card === "hunt")!;
const view: View = { ...step.view, cards: step.view.cards.map((c) => (c.card === "hunt" ? { ...c, speed: 2, bar_total: 7200 } : c)) };
const odds = catalog.text.fill("ui.fight.odds", { lost: "2", of: "5" });

expect("the fixture's hunt is in the view and fights", [hunt !== undefined, catalog.cards.get("hunt")?.fight !== null], [true, true]);
const lines = walkLines(catalog, view, place(["nowhere", "hunt"]));
expect("a walk the view lacks has no line; the hunt's terms are its card's", lines.map((l) => [l.card, l.label, l.time, l.risk]),
  [["hunt", catalog.cardLabel("hunt"), catalog.format.duration(3600), odds]]);
const unfought: View = { ...view, fights: view.fights.map((f) => (f.runner === "hunt" ? { ...f, fought: 0 } : f)) };
expect("odds unknown until fought", walkLines(catalog, unfought, place(["hunt"]))[0]!.risk, catalog.text.get("ui.fight.odds_unknown"));
const stopped: View = { ...view, cards: view.cards.map((c) => (c.card === "hunt" ? { ...c, speed: 0 } : c)) };
expect("no time at speed 0", walkLines(catalog, stopped, place(["hunt"]))[0]!.time, "");

const far = view.cards.find((c) => c.card === "far_hunt") ?? { ...hunt, card: "far_hunt" };
const withFar: View = { ...view, cards: [...view.cards.filter((c) => c.card !== "far_hunt"), far] };
const [farLine] = walkLines(catalog, withFar, place(["far_hunt"]));
expect("a walk with no fight says so, and names what it takes as a need does", [farLine!.risk, farLine!.takes],
  ["no fight", `${catalog.storeTitle("wood")} 2`]);
expect("lines follow the place's order", walkLines(catalog, withFar, place(["far_hunt", "hunt"])).map((l) => l.card), ["far_hunt", "hunt"]);
