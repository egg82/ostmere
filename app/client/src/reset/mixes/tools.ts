// The line of rarer things beside the tiles: back to the mix, add a card, share evenly, save as a new mix or delete this one, the day's rules, and who else has it.
import { el } from "../../ui/dom";
import { listed } from "../shell/amounts";
import type { ScreenContext } from "../shell/screen";
import type { Editing } from "./editing";
import { offered } from "./offered";
import { rulesOpen } from "./rules/ruleset";
import { alike, evenly, kept } from "./shares";

export function mixTools(ctx: ScreenContext, on: { back(): void; add(): void; evenly(): void; saveNew(): void; drop(): void; rules(): void }): { node: HTMLElement; draw(now: Editing, label: string, offering: boolean): void } {
  const node = el("div", "mix-tools");
  const [back, add, even, saveNew, drop, rules] = [on.back, on.add, on.evenly, on.saveNew, on.drop, on.rules].map((press) => {
    const b = el("button", "quiet-button");
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  }) as [HTMLButtonElement, HTMLButtonElement, HTMLButtonElement, HTMLButtonElement, HTMLButtonElement, HTMLButtonElement];
  const sharers = el("p", "mix-sharers");
  rules.classList.add("to-rules");
  node.append(back, add, even, saveNew, drop, rules, sharers);
  return {
    node,
    draw: (now, label, offering) => {
      const { view, mix } = now;
      const home = now.showing.kind === "mix";
      const others = now.users.people;
      node.classList.toggle("first", !home);
      back.textContent = `\u2039\u00a0\u00a0${label}`;
      back.setAttribute("aria-label", `${ctx.word("back")}, ${label}`);
      add.textContent = ctx.word("add");
      even.textContent = ctx.word("share_evenly");
      saveNew.textContent = ctx.word("save_new");
      drop.textContent = ctx.word("delete_mix");
      rules.textContent = ctx.word("rules");
      rules.hidden = !home || !rulesOpen(view);
      drop.hidden = !home || mix.mix === "";
      back.hidden = home;
      add.hidden = !home || offering || offered(view, mix, now.draft.now).length === 0;
      even.hidden = !home || now.stopped || alike(now.draft.now, evenly(now.draft.now, now.gone));
      saveNew.hidden = !home || now.stopped || kept(now.draft.now).length === 0;
      sharers.textContent = home && others.length > 0 ? ctx.word("mix_users", { people: listed(others) }) : "";
      sharers.hidden = sharers.textContent === "";
    },
  };
}
