// The foot of the editor, always in sight: the day's rules, what is rarer, adding a job, and undo and save once something changed.
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";

export interface FootShown { rules: boolean; more: boolean; add: boolean; adding: boolean; undo: boolean; save: boolean; nobody: boolean; copy: boolean; saving: boolean; retrying: boolean }
export interface FootHooks { rules(): void; more(): void; add(): void; undo(): void; save(): void; nobody(): void; copy(): void }

export function mixFoot(ctx: ScreenContext, on: FootHooks): { node: HTMLElement; save: HTMLElement; copy: HTMLElement; more: HTMLElement; add: HTMLElement; draw(shown: FootShown): void } {
  const node = el("footer", "mt-foot");
  const button = (className: string, press: () => void): HTMLButtonElement => {
    const b = el("button", className);
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  };
  const rules = button("quiet-button to-rules", on.rules), more = button("quiet-button mt-more-open", on.more), add = button("main-button mt-add", on.add);
  const undo = button("quiet-button mt-undo", on.undo), save = button("main-button mt-save", () => { (save.getAttribute("aria-disabled") === "true" ? on.nobody : on.save)(); }), copy = button("quiet-button mt-copy", on.copy);
  undo.textContent = "\u21b6";
  more.setAttribute("aria-haspopup", "dialog");
  node.append(rules, more, add, undo, save, copy);
  return {
    node,
    save,
    copy,
    more,
    add,
    draw: (s) => {
      setText(rules, ctx.word("rules"));
      setText(more, ctx.word("mix_more"));
      setText(add, ctx.word("add_job"));
      setText(save, ctx.word("save"));
      setText(copy, ctx.word("copy_use"));
      // asked again, it says so, and that is what is read
      for (const name of ["aria-label", "title"]) {
        if (s.retrying) copy.removeAttribute(name);
        else copy.setAttribute(name, ctx.word("copy_use_tip"));
      }
      copy.hidden = !s.copy;
      undo.setAttribute("aria-label", ctx.word("undo"));
      rules.hidden = !s.rules;
      more.hidden = !s.more;
      add.hidden = !s.add;
      add.setAttribute("aria-expanded", String(s.adding));
      undo.hidden = !s.undo;
      save.hidden = !s.save;
      save.setAttribute("aria-disabled", String(s.nobody));
      for (const b of [save, copy]) {
        if (s.saving) b.setAttribute("aria-busy", "true");
        else b.removeAttribute("aria-busy");
      }
    },
  };
}
