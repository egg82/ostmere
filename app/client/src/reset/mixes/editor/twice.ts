// A draft whose mix was changed elsewhere since: both are drawn, and nothing can be saved until the player has picked one.
import { el } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { hueOf } from "../bar";
import { percent } from "../facts";
import { WHOLE, type Part } from "../shares";

export function conflict(ctx: ScreenContext, on: { take(): void; keep(): void }): { node: HTMLElement; draw(both: { saved: readonly Part[]; mine: readonly Part[] } | null): void } {
  const node = el("section", "mix-twice");
  const title = el("p", "twice-title");
  const saved = version(on.take);
  const mine = version(on.keep);
  node.setAttribute("role", "status");
  node.append(title, saved.button, mine.button);
  return {
    node,
    draw: (both) => {
      node.hidden = both === null;
      if (!both) return;
      title.textContent = ctx.word("mix_moved");
      saved.draw(ctx.word("use_saved"), both.saved);
      mine.draw(ctx.word("keep_mine"), both.mine);
    },
  };
}

function version(press: () => void): { button: HTMLElement; draw(word: string, parts: readonly Part[]): void } {
  const button = el("button", "quiet-button twice-one");
  button.type = "button";
  button.addEventListener("click", press);
  return {
    button,
    draw: (word, parts) => {
      const strip = el("span", "twice-strip");
      parts.forEach((p, i) => {
        const seg = el("span", `twice-seg ${hueOf(i)}`, p.share / WHOLE >= 0.12 ? `${percent(p.share)}%` : "");
        seg.style.width = `${(p.share / WHOLE) * 100}%`;
        strip.append(seg);
      });
      button.replaceChildren(el("span", "", word), strip);
    },
  };
}
