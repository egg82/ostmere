// The foot of the editor, always in sight: the day's rules, what is rarer, adding a job, and undo and save once something changed.
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";

export interface FootShown { rules: boolean; more: boolean; add: boolean; adding: boolean; undo: boolean; save: boolean; saving: boolean; says: string; all: boolean }
export interface FootHooks { rules(): void; more(): void; add(): void; undo(): void; save(): void; saveAll(): void }

export function mixFoot(ctx: ScreenContext, on: FootHooks): { node: HTMLElement; save: HTMLElement; more: HTMLElement; draw(shown: FootShown): void } {
  const node = el("footer", "mt-foot");
  const button = (className: string, press: () => void): HTMLButtonElement => {
    const b = el("button", className);
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  };
  const rules = button("quiet-button to-rules", on.rules), more = button("quiet-button mt-more-open", on.more), add = button("quiet-button mt-add", on.add);
  const undo = button("quiet-button mt-undo", on.undo), save = button("main-button", on.save), all = button("quiet-button mt-save-all", on.saveAll);
  undo.textContent = "\u21b6";
  more.setAttribute("aria-haspopup", "dialog");
  node.append(rules, more, add, undo, save, all);
  return {
    node,
    save,
    more,
    draw: (s) => {
      setText(rules, ctx.word("rules"));
      setText(more, ctx.word("mix_more"));
      setText(add, ctx.word("add_job"));
      setText(save, s.says);
      setText(all, ctx.word("save_all"));
      all.hidden = !s.all;
      undo.setAttribute("aria-label", ctx.word("undo"));
      rules.hidden = !s.rules;
      more.hidden = !s.more;
      add.hidden = !s.add;
      add.setAttribute("aria-expanded", String(s.adding));
      undo.hidden = !s.undo;
      save.hidden = !s.save;
      if (s.saving) save.setAttribute("aria-busy", "true");
      else save.removeAttribute("aria-busy");
    },
  };
}
