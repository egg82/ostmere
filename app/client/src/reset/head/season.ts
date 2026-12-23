// The season's card (SC45): its name, what it changes, what comes next from the sign on, and that nothing is counting before it.
import { el } from "../../ui/dom";
import { days } from "../shell/clock";
import type { ScreenContext } from "../shell/screen";
import type { Folded } from "./head";

export function seasonCard(ctx: ScreenContext): Folded {
  const panel = el("div", "season-panel");
  return {
    panel,
    draw(view) {
      if (view.season === null) return null;
      const { name, effects, next, days_left } = view.season;
      const sign = next === null || days_left === null ? null : { next, days_left };
      const said = sign === null ? ctx.word("season_open") : turns(ctx, sign);
      panel.replaceChildren(...effects.map((e) => el("p", "", e)), el("p", sign ? "sign" : "no-sign", said));
      const under = el("span", "tile-under");
      if (sign) {
        const short = el("span", "tile-sign");
        short.setAttribute("aria-hidden", "true");
        short.append(el("span", "tile-may-cut", `\u2192 ${sign.next}`), el("span", "", `\u2264 ${days(sign.days_left)}`));
        under.append(short, el("span", "heard-only", said));
      } else under.append(el("span", "tile-may-cut", effects[0] ?? ""));
      return [el("span", "heard-only", `${ctx.word("heading/season")}: `), ...(name === null ? [] : [el("span", "tile-name", name)]), under];
    },
  };
}

function turns(ctx: ScreenContext, sign: { next: string; days_left: number }): string {
  const season = sign.next;
  return sign.days_left <= 1 ? ctx.word("season_next_one", { season }) : ctx.word("season_next", { season, n: String(sign.days_left) });
}

