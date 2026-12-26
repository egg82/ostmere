// A tap on a card's row (SC23): it starts the card, puts it in Next while other work has the hands, or opens what the card asks first.
import { tapFeedback } from "../../ui/dom";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { type Card, going, handsOn, onlyShares, shortBy, underWay } from "./facts";
import { inNext, runOnce, tapInNext, waits } from "./run";

/** Who goes, or a setting, comes before the start. */
const asksFirst = (card: Card): boolean => card.settings.length > 0 || card.most > 0;

function startOf(view: View, card: Card): Action | null {
  // taking up what was left asks nothing again: its settings were read as the stage started
  if (onlyShares(card) || card.blocked !== null || asksFirst(card) && !card.nobody_on) return null;
  // short of a store before anything is begun, it opens with what is short (775)
  if (!underWay(view, card) && card.price.some((p) => shortBy(p) > 0)) return null;
  return runOnce(view, card) ?? (card.one_tap === "start" ? { kind: "send", card: card.card, person_ids: [] } : null);
}

const stuck = (view: View, card: Card): boolean =>
  card.blocked !== null || card.unmet_need !== null || card.cannot_go.length > 0 || going(view, card) || card.price.some((p) => shortBy(p) > 0);

/** Whether a tap starts the card, or opens what it asks first; any other tap only opens it. A job the mix is doing can be started too,
 *  where a tap takes the hands to it; the job the hands are on can't. */
export const canTap = (view: View, card: Card): boolean =>
  !handsOn(view, card) && !waits(view, card) && (card.share_ask || startOf(view, card) !== null || !stuck(view, card));

/** Its place in Next, for a card that asks nothing first. */
const nextOf = (view: View, card: Card): Action | null => (onlyShares(card) || asksFirst(card) && !card.nobody_on ? null : tapInNext(view, card));

/** `open` shows the card; `started` is told of a tap that starts it. If other work has the hands, or took them since the row was drawn, the tap
 *  puts it in Next, where the row says so. */
export function tileTap(ctx: ScreenContext, node: HTMLElement, tap: HTMLElement, does: { open(): void; started(card: string): void }): { said: HTMLElement; draw(card: Card, view: View): void } {
  let shown: { card: Card; view: View } | null = null;
  let down = false;
  const press = (): void => { node.classList.toggle("pressed", down || doing.busy); };
  const doing = new Doing(ctx, () => { tap.setAttribute("aria-busy", String(doing.busy)); press(); });
  const ask = async (start: Action): Promise<void> => {
    const got = await doing.ask(start);
    if (got === null || got === "done" || got.why !== "busy" || !shown) return;
    const { card, view } = shown, next = inNext(view, card);
    if (next) await doing.ask(next);
  };
  tap.addEventListener("click", () => {
    if (!shown) return;
    const { card, view } = shown;
    const start = canTap(view, card) ? startOf(view, card) : null, next = start ? null : nextOf(view, card);
    if (!start && !next) { does.open(); return; }
    tapFeedback();
    if (start) { does.started(card.card); void ask(start); } else if (next) void doing.ask(next);
  });
  tap.addEventListener("pointerdown", () => { down = true; press(); });
  for (const type of ["pointerup", "pointercancel", "pointerleave"]) tap.addEventListener(type, () => { down = false; press(); });
  return {
    said: doing.said,
    draw: (card, view) => {
      shown = { card, view };
      doing.draw(view);
    },
  };
}
