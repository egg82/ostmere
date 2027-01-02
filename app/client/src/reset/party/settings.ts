// A card's settings (SC30): what each choice changes, which one is in force, and when a change counts from. One that a card has for each
// place is on that place's row. A tap changes it at once, and what is tapped while that is on its way is sent after it.
import type { Wire } from "../../api/reset";
import { el, setText, tapFeedback } from "../../ui/dom";
import type { Action } from "../shell/actions";
import { held } from "../shell/focus";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import type { Part } from "../work/parts";
import { named } from "../talk/leads";
import { costNode } from "../questions/cost";
import { NOTHING } from "../questions/says";

type Setting = Wire["Setting"];

const sameOptions = (a: Setting, b: Setting): boolean => JSON.stringify(a.options) === JSON.stringify(b.options);

/** Settings that are the same thing for one place and another, together. */
function groupsOf(all: readonly Setting[]): Setting[][] {
  const out: Setting[][] = [];
  for (const s of all) {
    const mine = out.find((g) => s.at_place !== null && g[0]!.at_place !== null && g[0]!.name === s.name && g[0]!.counts_from === s.counts_from && sameOptions(g[0]!, s));
    if (mine) mine.push(s);
    else out.push([s]);
  }
  return out;
}

class Choices {
  readonly node = el("div", "choices");
  private readonly buttons = new Map<string, HTMLButtonElement>();

  constructor(ctx: ScreenContext, view: View, s: Setting, label: string, effects: boolean, pick: (option: string) => void) {
    this.node.setAttribute("role", "group");
    this.node.setAttribute("aria-label", label);
    this.node.classList.toggle("with-effects", effects);
    for (const o of s.options) {
      const button = el("button", "choice");
      button.type = "button";
      button.dataset["option"] = o.option;
      button.append(el("span", "choice-name", o.name), ...(effects && o.effect !== null ? [" ", el("span", "choice-effect", o.effect)] : []));
      if (o.blocked) button.setAttribute("aria-disabled", "true");
      button.addEventListener("click", () => { if (!o.blocked) pick(o.option); });
      this.buttons.set(o.option, button);
      const cost = costNode(ctx, view, { ...NOTHING, cost: o.cost }, o.option, new Set());
      if (cost) button.append(cost);
      this.node.append(button);
    }
  }

  /** `coming` is the one asked for and not yet answered. */
  draw(option: string, coming: string | undefined): void {
    for (const [id, b] of this.buttons) {
      b.setAttribute("aria-pressed", String(id === option));
      if (id === coming) b.setAttribute("aria-busy", "true");
      else b.removeAttribute("aria-busy");
    }
  }
}

/** A box for each setting, or for each that several places have; `rows` is given its buttons. */
function boxes(ctx: ScreenContext, view: View, all: Setting[], rows: Map<string, Choices>, wish: (s: Setting, option: string) => void, placed: (tag: "p" | "span", s: Setting) => HTMLElement): HTMLElement[] {
  return groupsOf(all).map((group) => {
    const first = group[0]!;
    const box = el("div", "setting");
    box.append(el("h4", "part-title", first.name));
    if (group.length === 1) {
      const at = first.at_place;
      const one = new Choices(ctx, view, first, at ? `${first.name}: ${at.name}` : first.name, true, (o) => wish(first, o));
      rows.set(first.setting, one);
      box.append(...(at ? [placed("p", first)] : []), one.node);
    } else {
      const told = el("dl", "effects");
      for (const o of first.options) if (o.effect !== null) told.append(el("dt", "", o.name), el("dd", "", o.effect));
      const places = el("ul", "setting-places");
      for (const s of group) {
        const row = el("li", "setting-row");
        const one = new Choices(ctx, view, s, `${s.name}: ${s.at_place!.name}`, false, (o) => wish(s, o));
        rows.set(s.setting, one);
        row.append(placed("span", s), one.node);
        places.append(row);
      }
      box.append(told, places);
    }
    if (first.counts_from !== null) box.append(el("p", "counts-from", first.counts_from));
    return box;
  });
}

export interface Picker {
  readonly node: HTMLElement;
  readonly said: HTMLElement;
  draw(settings: Setting[], view: View, here: string | null): void;
}

/** A view's settings as boxes of choices; `asks` is what a pick of one asks for. */
export function pickerPart(ctx: ScreenContext, asks: (setting: string, option: string) => Action): Picker {
  const node = el("section", "settings");
  const list = el("div", "settings-list");
  const again = el("button", "quiet-button");
  const rows = new Map<string, Choices>();
  /** The newest wish for each setting that isn't in force yet, in the order they were made. */
  const wishes = new Map<string, string>();
  let shown: Setting[] = [];
  let made = "";
  const show = (): void => {
    for (const s of shown) rows.get(s.setting)?.draw(s.option, wishes.get(s.setting));
    again.hidden = !doing.unanswered;
    if (doing.unanswered) setText(again, ctx.word("try_again"));
  };
  const doing = new Doing(ctx, show);
  again.type = "button";
  again.addEventListener("click", () => { void send(); });
  node.append(list, doing.said, again);

  async function send(): Promise<void> {
    if (doing.busy) return;
    for (let next = wishes.entries().next().value; next; next = wishes.entries().next().value) {
      const [setting, option] = next;
      const got = await doing.ask(asks(setting, option), ctx.actions.untold);
      if (got === null) return;   // no answer: the wish stands for another try
      if (got !== "done") wishes.clear();
      else if (wishes.get(setting) === option) wishes.delete(setting);
      show();
    }
  }

  function wish(s: Setting, option: string): void {
    const now = shown.find((x) => x.setting === s.setting)?.option;
    if (!doing.busy && !ctx.actions.untold && now === option) return;
    tapFeedback();
    wishes.delete(s.setting);
    wishes.set(s.setting, option);
    show();
    void send();
  }

  return {
    node,
    said: doing.said,
    draw: (settings, view, here) => {
      shown = settings;
      doing.draw();
      if (!doing.busy && !doing.unanswered) wishes.clear();
      const shape = JSON.stringify([here, view.places.map((p) => p.place), shown.map((s) => ({ ...s, option: "" }))]);
      if (shape !== made) { const back = held(list); made = shape; rows.clear(); list.replaceChildren(...boxes(ctx, view, shown, rows, wish, (tag, s) => {
        const node = el(tag, "setting-place");
        node.append(named(ctx, view, "place", s.at_place!.id, s.at_place!.name, here));
        return node;
      })); back?.(list); }   // else the buttons stay, and focus with them
      node.hidden = shown.length === 0;
      show();
    },
  };
}

export function settingsPart(ctx: ScreenContext): Part {
  let card = "";
  const picker = pickerPart(ctx, (setting, option) => ({ kind: "change_setting", card, setting, option }));
  return {
    node: picker.node,
    said: picker.said,
    draw: ({ card: now, view, here }) => {
      card = now.card;
      picker.draw(now.settings, view, here);
    },
  };
}
