// What the Map page says about walking to a place (contract/town/map.txt, "MAP"): one line for each of the place's walks
// (PlaceInfo.walks) the view holds, with the numbers its card shows: the time one whole walk takes now (none while its
// speed is 0), what it takes, as the card's needs name it, and its odds (the fight's, unknown until fought) or that it
// has no fight; and which cards are walks, so the Tasks page leaves them to the Map. Pure.
import type { View } from "../../api/types";
import type { Catalog } from "../page/catalog";
import { revealed, type Place } from "./mapsheet";
import { fightOf, oddsWords } from "../ledger/fights";
import { UI } from "../page/text";

/** The cards a revealed place lists in its walks: walked on the Map, under their place, and never listed on the Tasks page.
 * Decided by PlaceInfo.walks alone. */
export function walkCards(catalog: Catalog, view: View): Set<string> {
  return new Set(revealed(catalog, view).flatMap((p) => p.walks));
}

/** One walk to a place, as its row on the Map page. */
export interface WalkLine { card: string; label: string; time: string; takes: string; risk: string }

export function walkLines(catalog: Catalog, view: View, place: Place): WalkLine[] {
  const { text, format, content } = catalog;
  return place.walks.flatMap((id) => {
    const card = view.cards.find((c) => c.card === id), info = catalog.cards.get(id);
    if (card === undefined || info === undefined) return [];
    const fight = fightOf(view, id);
    const risk = info.fight === null ? text.get(UI.mapWalkSafe)
      : fight === undefined ? text.get(UI.fightOddsUnknown) : oddsWords(text, fight, content.scales.bp);
    return [{
      card: id, label: catalog.cardLabel(id), time: card.speed > 0 ? format.duration(Math.ceil(card.bar_total / card.speed)) : "", risk,
      takes: info.inputs.map((a) => `${catalog.storeTitle(a.store)} ${format.level(a.quantity)}`).join(", "),
    }];
  });
}
