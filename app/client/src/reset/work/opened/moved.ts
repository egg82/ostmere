// The rows of an open card, one for each store that the job takes or gives: now and after, and how the store goes (SC23).
import type { Wire } from "../../../api/reset";
import { el, only } from "../../../ui/dom";
import { allLaid, given, storeOf, taken } from "../../head/moves";
import { lasts, rateOf, writeRate } from "../../head/rates";
import { change, storeLine } from "../../mixes/editor/does";
import { fill } from "../../places/townsrow";
import { heldAt, underWritten } from "../../shell/amounts";
import { span } from "../../shell/clock";
import type { ScreenContext, View } from "../../shell/screen";
import { ledTo, named } from "../../talk/leads";
import { shortBy, type Card } from "../facts";
import { fullFor, madeBy } from "../tile";

/** `says`: now and after. `goes`: the store whose rate and end stand under it. `there`: the part of what it asks that there is, where that is short. */
interface Move { key: string; id: string; name: string; says: (Node | string)[]; goes: View["stores"][number] | undefined; there: number | null; misses?: number; gathering?: Wire["Price"]["gathering"]; whole?: boolean }

/** A store that it both takes and gives has two rows, and says once how it goes. One that is full says that alone, or which build takes what is made (863),
 * but to a load that goes in whole, which says nothing of it (847). */
export function movesOf(ctx: ScreenContext, view: View, card: Card): Move[] {
  const takes = card.price.map((p, at): Move => ({
    key: `${at}/${p.store}`, id: p.store, name: p.name, says: [taken(ctx, view, p)], goes: allLaid(p) ? undefined : storeOf(view, p.store), there: shortBy(p) > 0 ? 1 - shortBy(p) / p.need_units : null, misses: shortBy(p) > 0 ? p.need_units - p.laid_units : undefined, gathering: p.gathering }));
  const gives = madeBy(view, card).map((s): Move => {
    const full = fullFor(ctx, card, s), into = full && card.laid_for ? [ctx.word("laid_by", { card: card.laid_for.name })] : null;
    return { key: `to/${s.store}`, id: s.store, name: s.name, says: into ?? (full ? [] : given(ctx, view, card, s) ?? []), goes: into || takes.some((t) => t.id === s.store) ? undefined : s.row, there: null, whole: card.makes_whole.includes(s.store) };
  });
  return [...takes, ...gives];
}

/** When there will be enough for this price at the pace of now. Nothing where it isn't filling, stops short of it (SC23), or the rate
 * ends before it (953). */
function enoughIn(ctx: ScreenContext, store: View["stores"][number], wanted: number): string[] {
  if (!store.now) return [];
  const rate = rateOf(store), missing = wanted - heldAt(store.now, ctx.now()), room = store.cap === null || store.cap >= wanted;
  const holds = store.rate_until === null || ctx.now() + missing / rate <= store.rate_until;
  return rate > 0 && missing > 0 && room && holds ? [ctx.word("enough_in", { d: span(missing / rate) })] : [];
}

/** The engine's time for a store that also fills the job's pile, since the store's own rate leaves that out. */
function gatheredIn(ctx: ScreenContext, { enough_at }: NonNullable<Wire["Price"]["gathering"]>): string[] {
  return enough_at !== null && enough_at > ctx.now() ? [ctx.word("enough_in", { d: span(enough_at - ctx.now()) })] : [];
}

/** The store's name is to tap, so it is kept; what there is of it moves. */
export function moveRow(ctx: ScreenContext, view: View, m: Move, row: HTMLElement): void {
  if (row.childElementCount === 0) row.append(el("span", "price-name"));
  const name = row.firstElementChild as HTMLElement, n = el("span", "price-n"), out = [name, n];
  row.className = m.there === null ? "price-row" : "price-row short";
  fill(name, [m.name, ledTo(view, [{ to: "store", id: m.id, words: m.name }])], () => [named(ctx, view, "store", m.id, m.name)]);
  n.append(...m.says);
  if (m.there !== null) {
    const bar = el("span", "pile");
    bar.style.setProperty("--full", String(m.there));
    out.push(bar);
  }
  if (m.goes?.now) {
    const line = storeLine(ctx, { view, owner: "player", was: "view", after: null }, m.goes, null, false), { right } = line;
    const under = m.misses !== undefined ? m.gathering ? gatheredIn(ctx, m.gathering) : enoughIn(ctx, m.goes, m.misses) : m.whole && lasts(ctx, m.goes)?.shape === "full" ? [] : line.under ?? [];
    const goes = el("span", "price-goes");
    // while it gathers, the rate is the one that the time is made of: what comes in to the store and the pile
    const rate = m.gathering?.rate ?? m.goes.now.rate, comes = m.gathering ? underWritten(rate * 3600) ? [] : [change(ctx, null, writeRate(rate)), ` ${ctx.word("heading/an_hour")}`] : right;
    for (const said of [under, rate === 0 ? [] : comes].filter((s) => s.length > 0)) {
      const part = el("span");
      part.append(...said);
      goes.append(part);
    }
    if (goes.childElementCount > 0) out.push(goes);
  }
  only(row, out);
}
