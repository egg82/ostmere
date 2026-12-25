// The way in from the work page: today's hands row (css/panel.css, ".hands"), drawn from what says.ts says of the day.
import { el, setText } from "../../ui/dom";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { hueOf } from "./bar";
import type { Drafts } from "./drafts";
import { mixList } from "./hands";
import { daySays, type DaySays } from "./says";
import { rulesOpen } from "./rules/ruleset";
import { WHOLE } from "./shares";

/** Whose day it is, by the word for a person or for a crew. */
export function dayName(ctx: ScreenContext, day: View["days"][number]): string {
  return day.is_crew ? ctx.word("day_of_crew", { crew: day.name }) : ctx.word("day_of", { person: day.name });
}

/** The mix's row: its button, the list of mixes, and the way to the day's rules. */
export function dayEntry(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "mix-entry");
  const row = el("div", "to-day hands"), label = el("span", "hands-label"), body = el("div"), before = el("span", "hands-part"), after = el("span", "hands-part");
  const edit = el("button");
  edit.type = "button";
  let owner = "";
  edit.addEventListener("click", () => { open(owner); });
  body.append(before, edit, " ", after);
  row.append(label, " ", body);
  const rules = el("button", "quiet-button to-rules");
  rules.type = "button";
  rules.addEventListener("click", () => { ctx.goTo({ page: "rules", id: owner }); });
  const mixes = mixList(ctx, "quiet-button hands-pick", (mix) => { open(owner, mix); });
  node.append(row, mixes.node, rules);
  return {
    node,
    draw: (view) => {
      const says = daySays(ctx, drafts, view);
      node.hidden = !says || !partOpen(view, "mix");
      rules.hidden = !rulesOpen(view);
      if (!says) return;
      setText(rules, ctx.word("rules"));
      mixes.draw(view);
      owner = says.owner;
      row.classList.toggle("waits", says.waits);
      row.classList.toggle("greyed", says.stopped !== "");
      setText(label, ctx.word("hands"));
      setText(edit, ctx.word(says.mix ? "edit" : "new_mix"));
      edit.className = says.mix ? "hands-edit" : "offer-both";
      body.className = says.mix ? "hands-body" : "hands-offer";
      before.replaceChildren(...(says.mix ? running(says, says.mix) : offer(says)));
      after.replaceChildren(says.mix
        ? line("hands-more", [["day-over", says.over], ["hands-status", says.stopped], ["hands-wasted", says.full ? ctx.word("store_full", { item: says.full }) : ""]])
        : line("hands-more", [["hands-draft", says.draft], ["day-over", says.over]]));
    },
  };
}

/** The words there are, with a space after each. */
function line(className: string, said: readonly (readonly [string, string])[]): HTMLElement {
  const node = el("span", className);
  node.append(...said.filter(([, text]) => text !== "").flatMap(([name, text]) => [el("span", name, text), " "]));
  return node;
}

function offer(says: DaySays): HTMLElement[] {
  if (says.parts.length === 0) return [];
  const names = el("span", "offer-names");
  says.parts.forEach((name, i) => {
    if (i > 0) names.append(el("span", "offer-plus", "+"), " ");
    names.append(el("span", `offer-name ${hueOf(i)}`, name), " ");
  });
  return [names];
}

function running(says: DaySays, mix: NonNullable<DaySays["mix"]>): HTMLElement[] {
  const strip = el("span", "twice-strip");
  strip.append(...mix.parts.map(({ share, empty }, i) => {
    const seg = el("span", `twice-seg ${hueOf(i)}${empty ? " empty" : ""}`);
    seg.style.width = `${(share / WHOLE) * 100}%`;
    return seg;
  }));
  return [strip, line("hands-meta", [["hands-mix-name", mix.name], ["hands-idle", says.idle], ["hands-then", says.then], ["hands-draft", says.draft]])];
}
