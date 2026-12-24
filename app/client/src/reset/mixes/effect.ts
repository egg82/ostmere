// What the edit does, beside how things are: each open goal, the stores, and each skill's next level. A goal opens the cards that make what holds it back.
import { el, keyed } from "../../ui/dom";
import { LOW_UNDER_SCENE } from "../../ui/layout";
import type { Wire } from "../../api/reset";
import type { ScreenContext, View } from "../shell/screen";
import { goalLines, skillLines, storeLines, type SkillLine, type StoreLine } from "./facts";

/** As many as stay on screen under the largest mix. The rest are counted, and open on a tap. */
const MOST_STORES = 8;

export interface EffectShown { view: View; after: Wire["Preview"] | null; waiting: boolean; full: string[]; limit: string | null }

export function effects(ctx: ScreenContext, toStore: (store: string) => void): { node: HTMLElement; draw(shown: EffectShown): void } {
  const node = el("section", "mix-effect");
  const goals = el("div", "effect-goals");
  const head = el("p", "effect-head");
  const list = el("ul", "effect-stores");
  const full = el("div", "effect-full");
  const more = el("button", "effect-more quiet-button");
  const skills = el("ul", "effect-skills");
  goals.setAttribute("aria-live", "polite");
  more.type = "button";
  let all = false;
  let last: EffectShown | null = null;
  let made = new Map<string, { node: HTMLButtonElement }>();
  more.addEventListener("click", () => { all = !all; if (last) draw(last); });
  node.append(goals, full, head, list, more, skills);

  function draw(shown: EffectShown): void {
    last = shown;
    const { view, after } = shown;
    node.setAttribute("aria-busy", String(shown.waiting));
    const lines = goalLines(ctx, view, after);
    made = keyed(goals, lines, (g) => g.card, made, () => {
      const button = el("button", "effect-goal");
      button.type = "button";
      button.addEventListener("click", () => { const store = button.dataset["store"]; if (store) toStore(store); });
      return { node: button };
    });
    for (const g of lines) {
      const button = made.get(g.card)!.node;
      const store = g.limit?.id ?? null;
      button.disabled = store === null;
      button.setAttribute("aria-pressed", String(store !== null && store === shown.limit));
      button.dataset["store"] = store ?? "";
      button.replaceChildren(el("span", "goal-name", g.name), " ", change(ctx, g.now, g.after), " ", el("span", "goal-limit", g.limited));
    }
    full.replaceChildren(...shown.full.map((f) => el("p", "", f)));
    const every = storeLines(ctx, view, after);
    // where the stores stand beside the editor, it has only those the edit changes
    const stores = window.matchMedia(LOW_UNDER_SCENE).matches ? every.filter((s) => s.changed) : every;
    head.replaceChildren(el("span", "", ctx.word("heading/stores")), " ",
      el("span", "", ctx.word("heading/an_hour")));
    head.hidden = stores.length === 0;
    list.replaceChildren(...stores.slice(0, all ? stores.length : MOST_STORES).map((s) => storeRow(ctx, s)));
    more.hidden = stores.length <= MOST_STORES;
    more.setAttribute("aria-expanded", String(all));
    more.textContent = all ? ctx.word("less") : `${ctx.word("more")} (${stores.length - MOST_STORES})`;
    skills.replaceChildren(...skillLines(ctx, after).map((s) => skillRow(ctx, s)));
  }
  return { node, draw };
}

function storeRow(ctx: ScreenContext, s: StoreLine): HTMLElement {
  const row = el("li", `effect-store ${s.way}${s.changed ? " changed" : ""}`);
  row.append(el("span", "store-name", s.name), " ", change(ctx, s.now, s.after), " ", el("span", "store-until", s.until));
  return row;
}

function skillRow(ctx: ScreenContext, s: SkillLine): HTMLElement {
  const row = el("li", "effect-skill");
  row.append(el("span", "goal-name", s.name), " ", change(ctx, s.now, s.after));
  return row;
}

/** "now → after", read out as the two words. The same both ways is said once. */
function change(ctx: ScreenContext, now: string, after: string | null): HTMLElement {
  const said = el("span", "change");
  if (after === null || after === now) { said.append(el("b", "", now)); return said; }
  const arrow = el("span", "arrow", " \u2192 ");
  arrow.setAttribute("aria-hidden", "true");
  said.append(el("span", "heard-only", `${ctx.word("now")} `), el("span", "was", now), arrow, el("span", "heard-only", ` ${ctx.word("after")} `), el("b", "", after));
  return said;
}

