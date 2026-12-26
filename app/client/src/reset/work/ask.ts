// How much of the player's day a job gets, asked on its card with the keys of a share and when each would have it done; a press
// gives the share and starts it (765).
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { freeId } from "../mixes/editing";
import { landsIn } from "../mixes/facts";
import { Forecast, Way } from "../mixes/forecast";
import { keyFace, SHARES, THIRD } from "../mixes/keys";
import { kept, PERCENT, withShare } from "../mixes/shares";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import type { Part } from "./parts";

/** The card's share put into the player's running mix: a copy of it where somebody else runs it too (773). */
function startShare(view: View, card: string, share: number): Action {
  const [mine, ...others] = view.days;
  const mix = view.mixes.find((m) => m.mix === (mine?.running ?? mine?.active));
  const shared = others.some((d) => d.running === mix?.mix || d.active === mix?.mix);
  const parts = kept(withShare(mix?.parts ?? [], { kind: "card", id: card }, share));
  return { kind: "start_share", card, mix: mix && !shared ? mix.mix : freeId(view), parts };
}

/** `keys`: which there are, in a hundred. `marked`: the one that stands for how things are, or null. */
export function askPart(ctx: ScreenContext, keys: readonly number[] = SHARES, marked: (card: Wire["Card"]) => number | null = () => null): Part {
  const node = el("section", "card-ask");
  const question = el("p"), row = el("div", "mt-keys");
  const way = new Way();
  let shown: { card: Wire["Card"]; view: View } | null = null;
  const doing = new Doing(ctx, () => { node.setAttribute("aria-busy", String(doing.busy)); });
  const made = keys.map((key) => {
    const b = el("button"), share = el("b", "", String(key)), when = el("span");
    b.type = "button";
    b.append(share, " ", when);
    b.addEventListener("click", () => {
      if (!shown) return;
      void doing.ask(startShare(shown.view, shown.card.card, key === 33 ? THIRD : key * PERCENT)).then((got) => { if (got === "done") node.closest("dialog")?.close(); });
    });
    row.append(b);
    const forecast: Forecast = new Forecast(ctx.actions, () => {
      const after = forecast.after, landing = after?.landings.find((l) => l.card === shown?.card.card);
      setText(when, after && landing ? landsIn(ctx, landing.lands_at, after) ?? "" : "");
    }, false, way);
    return { key, b, forecast };
  });
  row.setAttribute("role", "group");
  node.append(question, row, doing.said);
  return {
    node,
    said: doing.said,
    draw: ({ card, view }) => {
      shown = { card, view };
      doing.draw(view);
      node.hidden = !card.share_ask;
      if (node.hidden) return;
      setText(question, ctx.word("share_ask"));
      for (const { key, b, forecast } of made) {
        keyFace(ctx, key, b, b.querySelector("b")!);
        b.setAttribute("aria-pressed", String(marked(card) === key));
        forecast.try([startShare(view, card.card, key === 33 ? THIRD : key * PERCENT)]);
      }
    },
  };
}
