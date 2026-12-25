// The way in from the work page: today's hands row (css/panel.css, ".hands"), drawn from what says.ts says of the day.
import { el, setText } from "../../ui/dom";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { hueOf } from "./bar";
import type { Drafts } from "./drafts";
import { daySays, type DaySays } from "./says";
import { rulesOpen } from "./rules/ruleset";
import { WHOLE } from "./shares";

/** Whose day it is, by the word for a person or for a crew. */
export function dayName(ctx: ScreenContext, day: View["days"][number]): string {
  return day.is_crew ? ctx.word("day_of_crew", { crew: day.name }) : ctx.word("day_of", { person: day.name });
}

/** The mix's row, with the ways to a new mix and to the day's rules beside it. */
export function dayEntry(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "mix-entry");
  const row = el("button", "to-day hands");
  row.type = "button";
  let owner = "";
  row.addEventListener("click", () => { open(owner); });
  const rules = el("button", "quiet-button to-rules");
  rules.type = "button";
  rules.addEventListener("click", () => { ctx.goTo({ page: "rules", id: owner }); });
  const added = el("button", "quiet-button mix-new");
  added.type = "button";
  added.addEventListener("click", () => { open(owner, ""); });
  node.append(row, added, rules);
  return {
    node,
    draw: (view) => {
      const says = daySays(ctx, drafts, view);
      node.hidden = !says || !partOpen(view, "mix");
      rules.hidden = !rulesOpen(view);
      if (!says) return;
      setText(rules, ctx.word("rules"));
      setText(added, ctx.word("new_mix"));
      added.hidden = says.mix === null;
      owner = says.owner;
      row.classList.toggle("waits", says.waits);
      row.classList.toggle("greyed", says.stopped !== "");
      row.replaceChildren(el("span", "hands-label", ctx.word("hands")), " ", says.mix ? running(ctx, says, says.mix) : offer(ctx, says));
    },
  };
}

/** The words there are, each after a space, so that the button's name reads as they do. */
function line(className: string, said: readonly (readonly [string, string])[]): HTMLElement {
  const node = el("span", className);
  node.append(...said.filter(([, text]) => text !== "").flatMap(([name, text]) => [el("span", name, text), " "]));
  return node;
}

function offer(ctx: ScreenContext, says: DaySays): HTMLElement {
  const node = el("span", "hands-offer");
  if (says.parts.length > 0) {
    const names = el("span", "offer-names");
    says.parts.forEach((name, i) => {
      if (i > 0) names.append(el("span", "offer-plus", "+"), " ");
      names.append(el("span", `offer-name ${hueOf(i)}`, name), " ");
    });
    node.append(names);
  }
  node.append(el("span", "offer-both", ctx.word("new_mix")), " ", line("hands-more", [["hands-draft", says.draft], ["day-over", says.over]]));
  return node;
}

function running(ctx: ScreenContext, says: DaySays, mix: NonNullable<DaySays["mix"]>): HTMLElement {
  const node = el("span", "hands-body");
  const strip = el("span", "twice-strip");
  strip.append(...mix.parts.map(({ share, empty }, i) => {
    const seg = el("span", `twice-seg ${hueOf(i)}${empty ? " empty" : ""}`);
    seg.style.width = `${(share / WHOLE) * 100}%`;
    return seg;
  }));
  const meta = line("hands-meta", [["hands-mix-name", mix.name], ["hands-idle", says.idle], ["hands-then", says.then], ["hands-draft", says.draft]]);
  meta.append(el("span", "hands-edit", ctx.word("edit")));
  node.append(strip, " ", meta, line("hands-more", [["day-over", says.over], ["hands-status", says.stopped], ["hands-wasted", says.full ? ctx.word("hands_wasted", { item: says.full }) : ""]]));
  return node;
}
