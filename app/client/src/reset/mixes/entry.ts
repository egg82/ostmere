// The wide head of the work column: the mix's split with its percents, the mix's name, which is the list of mixes, and Edit.
import { el, setText } from "../../ui/dom";
import { hurtNow } from "../party/hurt";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { firstFull, hasHands } from "../work/facts";
import type { Drafts } from "./drafts";
import { headJob } from "./job";
import { afterJob, ruled } from "./list/list";
import { mixPick, mixSplit, partsOf } from "./list/pick";
import { daySays, type DaySays } from "./says";
import { opens } from "../sound/press";

/** Whose day it is, by the word for a person or for a crew. A crew of one named person is that person. */
export function dayName(ctx: ScreenContext, day: View["days"][number]): string {
  return day.kind === "crew" && day.person === null ? ctx.word("day_of_crew", { crew: day.name }) : ctx.word("day_of", { person: day.name });
}

export function dayEntry(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "th th-head");
  const what = el("div", "th-what"), mixed = mixSplit(), one = headJob(ctx);
  const state = el("p", "th-says");
  const first = el("button", "quiet-button to-day first"), offer = el("span", "offer-both"), draft = el("span", "hands-draft");
  const picked = mixPick(ctx, drafts, node, open), { mix, edit, list: mixes } = picked;
  let owner = "";
  first.type = "button";
  opens(first);
  first.append(offer, " ", draft);
  first.addEventListener("click", () => { open(owner, ""); });
  what.append(mixed.node, one.node);
  node.append(what, first, mixes.node, edit, state, mixes.said);

  /** Under one job nothing is idle, and the button says that the mix comes after. */
  function drawState(says: DaySays, alone: boolean, full: string, hurt: string | null): void {
    const said = [["hands-then", alone ? "" : says.then], ["hands-draft", says.mix ? says.draft : ""], ["hurt-until", alone ? "" : hurt ?? ""], [says.stands ? "hands-idle idle-said" : "hands-idle", alone || hurt !== null ? "" : says.idle], ["day-over", says.over], ["hands-status", says.stopped], ["hands-wasted", full]] as const;
    state.replaceChildren(...said.filter(([, text]) => text !== "").flatMap(([name, text]) => [el("span", name, text), " "]));
    state.hidden = state.children.length === 0;
  }

  return {
    node,
    draw: (view) => {
      const says = daySays(ctx, drafts, view);
      node.hidden = !says || !partOpen(view, "mix");
      if (!says) return;
      owner = says.owner;
      const day = view.days[0]!, runs = view.mixes.find((m) => m.mix === (day.running ?? day.active));
      first.hidden = says.mix !== null;
      mix.hidden = edit.hidden = says.mix === null;
      setText(offer, ctx.word("new_mix"));
      setText(draft, says.draft);
      const alone = hasHands(view) !== undefined, by = alone ? null : ruled(ctx, view, day);
      what.classList.toggle("one", alone);
      picked.draw(view, { owner, mix: runs, by, after: alone && runs ? afterJob(ctx, view, day) : "" });
      node.classList.toggle("waits", says.waits);
      node.classList.toggle("greyed", says.stopped !== "");
      edit.classList.toggle("glow", says.stopped !== "");
      mixed.draw(says.mix === null
        ? says.parts.map((name, i) => ({ key: `${i} ${name}`, name, share: null, faded: false }))
        : partsOf(view, runs, (i) => says.mix!.parts[i]?.faded ?? false));
      const full = firstFull(view);
      drawState(says, alone, full ? ctx.word("hands_wasted", { item: full.name }) : "", hurtNow(ctx, view, "player"));
      one.draw(view);
      mixes.draw(view, owner);
      if (mix.hidden || node.hidden) mixes.shut();
    },
  };
}
