// The top line: back, whose day it is, which mix they have, undo and save.
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";

export interface Choice { id: string; text: string }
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
  const person = el("select", "head-pick");
  const mix = el("select", "head-pick");
  back.textContent = "\u2039";
  undo.textContent = "\u21b6";
  person.addEventListener("change", () => { on.person(person.value); });
  mix.addEventListener("change", () => { on.mix(mix.value); });
  node.append(back, person, mix, undo, save);

  function draw(shown: HeadShown): void {
    back.setAttribute("aria-label", ctx.word("back"));
    undo.setAttribute("aria-label", ctx.word("undo"));
    person.setAttribute("aria-label", ctx.word("heading/people"));
    mix.setAttribute("aria-label", ctx.word("heading/which_mix"));
    fill(person, shown.people, shown.owner);
    fill(mix, shown.mixes, shown.mix);
    undo.disabled = !shown.undo;
    save.textContent = ctx.word("save");
    save.disabled = !shown.save;
    if (shown.saving) save.setAttribute("aria-busy", "true");
    else save.removeAttribute("aria-busy");
  }
  return { node, save, draw };
}

/** Redrawn only when it differs, since a phone closes an open picker whose choices change. */
export function fill(select: HTMLSelectElement, choices: Choice[], value: string): void {
  const shape = JSON.stringify(choices);
  if (select.dataset["shape"] !== shape) {
    select.dataset["shape"] = shape;
    select.replaceChildren(...choices.map((c) => {
      const o = el("option", "", c.text);
      o.value = c.id;
      return o;
    }));
  }
  select.value = value;
}
