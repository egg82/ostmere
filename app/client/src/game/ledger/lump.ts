// A tapped card takes its inputs in a lump over its few seconds of work, which the ledger line prints as a rate. That rate
// is an arrival's price paid, not a store being drained, so it does not by itself make the line red.
import type { LedgerLine, View } from "../../api/types";
import type { Catalog } from "../page/catalog";

/** Everything drawing the line down is a card a lane is tapping now, taking the store as one of its inputs. */
export function onlyTappedLumps(catalog: Catalog, view: View, line: LedgerLine): boolean {
  const tapped = new Set(view.lanes.flatMap((l) => (l.running_card === null ? [] : [l.running_card])));
  const draws = line.contributions.filter((c) => c.per_hour < 0);
  return draws.length > 0 && draws.every((c) => tapped.has(c.runner) && catalog.cards.get(c.runner)?.takes.includes(line.store) === true);
}
