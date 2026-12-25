// What an edit does past the rows: the goal's line under the bar while its time moves, the falling stores that no row makes, and the
// other changed stores behind one button.
import { el, setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { realStores } from "../shell/parts";
import { makes, side, storeLine, times, takes, type Line, type Sides } from "./does";

/** `makers` gets the store that limits the goal, whose button is pressed (SC40). */
export function goalLine(ctx: ScreenContext, makers: (store: string) => void): { node: HTMLElement; draw(sides: Sides, shown: string | null): void } {
  const node = el("p", "mt-goal");
  node.setAttribute("aria-live", "polite");
  const name = el("span"), short = el("button", "quiet-button mt-short"), time = el("span");
  short.type = "button";
  short.addEventListener("click", () => { makers(short.dataset["store"]!); });
  node.append(name, " ", short, " ", time);
  return {
    node,
    draw: ({ view, was, after }, shown) => {
      const moved = view.landings.flatMap((l) => {
        const to = after?.landings.find((a) => a.card === l.card)?.lands_at;
        const from = was === "view" ? l.lands_at : was?.landings.find((a) => a.card === l.card)?.lands_at;
        if (to === undefined || from === undefined || from === to) return [];
        const said = to === null ? [el("b", "", ctx.word("goal_never"))] : times(ctx, "goal_in", from === null ? null : from - ctx.now(), to - ctx.now());
        const limit = (after?.landings.find((a) => a.card === l.card) ?? l).short_of;
        return [{ name: l.name, said, limit: view.stores.some((s) => s.store === limit?.id) ? limit : null }];
      })[0];
      node.hidden = !moved;
      if (!moved) return;
      setText(name, moved.name);
      short.hidden = !moved.limit;
      if (moved.limit) {
        short.dataset["store"] = moved.limit.id;
        short.setAttribute("aria-expanded", String(shown === moved.limit.id));
        setText(short, moved.limit.name);
      }
      time.replaceChildren(...moved.said);
    },
  };
}

/** `cards` are the mix's, `open` the one whose row is open: what a row says isn't said again. */
export function restLines(ctx: ScreenContext, sides: Sides, cards: readonly string[], open: string | null): { falling: Line[]; other: Line[] } {
  const made = new Set(cards.flatMap((c) => makes(sides.view, c)).map((s) => s.store));
  const taken = new Set(open === null ? [] : takes(ctx, sides, open).map((s) => s.store));
  const left = realStores(sides.view).filter((s) => s.now && !made.has(s.store) && !taken.has(s.store));
  const falls = left.filter((s) => side(ctx, s, sides.after ?? sides.was).rate < 0);
  const other = left.filter((s) => !falls.includes(s) && sides.was !== null && side(ctx, s, sides.after ?? sides.was).rate !== side(ctx, s, sides.was).rate);
  const line = (s: (typeof left)[number]): Line => storeLine(ctx, sides, s, null, false);
  return { falling: falls.map(line), other: other.map(line) };
}
