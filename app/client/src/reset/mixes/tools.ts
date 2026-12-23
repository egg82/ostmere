// The line of rarer things beside the tiles: back to the mix, add a card, save as a new mix, and who else has this one.
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Editing } from "./editing";
import { offered } from "./offered";
import { kept } from "./shares";

export function mixTools(ctx: ScreenContext, on: { back(): void; add(): void; saveNew(): void }): { node: HTMLElement; draw(now: Editing, label: string): void } {
  const node = el("div", "mix-tools");
  const [back, add, saveNew] = [on.back, on.add, on.saveNew].map((press) => {
    const b = el("button", "quiet-button");
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  }) as [HTMLButtonElement, HTMLButtonElement, HTMLButtonElement];
  const sharers = el("p", "mix-sharers");
  node.append(back, add, saveNew, sharers);
  return {
    node,
    draw: (now, label) => {
      const { view, mix, day } = now;
      const home = now.showing.kind === "mix";
      const others = view.days.filter((d) => d.active === mix.mix && d.owner !== day.owner).map((d) => d.name);
      node.classList.toggle("first", !home);
      back.textContent = `\u2039\u00a0\u00a0${label}`;
      back.setAttribute("aria-label", `${ctx.word("back")}, ${label}`);
      add.textContent = ctx.word("add");
      saveNew.textContent = ctx.word("save_new");
      back.hidden = home;
      add.hidden = !home || offered(view, mix, now.draft.now).length === 0;
      saveNew.hidden = !home || now.stopped || kept(now.draft.now).length === 0;
      sharers.textContent = home && others.length > 0 ? [day.name, ...others].join(", ") : "";
      sharers.hidden = sharers.textContent === "";
    },
  };
}
