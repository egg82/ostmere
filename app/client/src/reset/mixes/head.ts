// The top line: back, whose day it is, which mix they have, undo and save.
import { el } from "../../ui/dom";
import { picker, type Choice } from "../shell/pick/picker";
import type { ScreenContext } from "../shell/screen";

export interface HeadShown { people: Choice[]; owner: string; mixes: Choice[]; mix: string; undo: boolean; save: boolean; saving: boolean }
export interface HeadHooks { back(): void; person(id: string): void; mix(id: string): void; undo(): void; save(): void }

export function mixHead(ctx: ScreenContext, on: HeadHooks): { node: HTMLElement; save: HTMLElement; draw(shown: HeadShown): void } {
  const node = el("header", "mix-head");
  const button = (className: string, press: () => void): HTMLButtonElement => {
    const b = el("button", className);
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  };
  const back = button("quiet-button head-sign", on.back);
  const undo = button("quiet-button head-sign", on.undo);
  const save = button("main-button", on.save);
  const person = personPick(ctx, on.person);
  const mix = picker("head-pick mix-pick", (id) => { on.mix(id); });
  back.textContent = "\u2039";
  undo.textContent = "\u21b6";
  node.append(back, person.node, mix.node, undo, save);

  function draw(shown: HeadShown): void {
    back.setAttribute("aria-label", ctx.word("back"));
    undo.setAttribute("aria-label", ctx.word("undo"));
    person.draw(shown.people, shown.owner);
    mix.draw(ctx.word("heading/which_mix"), shown.mixes, shown.mix);
    undo.disabled = !shown.undo;
    save.textContent = ctx.word("save");
    save.disabled = !shown.save;
    if (shown.saving) save.setAttribute("aria-busy", "true");
    else save.removeAttribute("aria-busy");
  }
  return { node, save, draw };
}

/** Whose day it is, and the others to turn to. */
export function personPick(ctx: ScreenContext, pick: (id: string) => void): { node: HTMLElement; draw(people: Choice[], owner: string): void } {
  const { node, draw } = picker("head-pick", pick);
  return { node, draw: (people, owner) => { draw(ctx.word("heading/people"), people, owner); } };
}
