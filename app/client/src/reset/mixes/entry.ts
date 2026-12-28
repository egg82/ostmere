// The wide head of the work column: the mix's split with its percents, the mix's name, which is the list of mixes, and Edit.
import { el, keyed, setText } from "../../ui/dom";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { firstFull, hasHands } from "../work/facts";
import { hueOf } from "./bar";
import type { Drafts } from "./drafts";
import { nameOf } from "./facts";
import { named } from "./hands";
import { headJob } from "./job";
import { afterJob, mixList, ruled, sayRuled } from "./list/list";
import { daySays, type DaySays } from "./says";
import { refOf, wholes, WHOLE } from "./shares";

/** Whose day it is, by the word for a person or for a crew. A crew of one named person is that person. */
export function dayName(ctx: ScreenContext, day: View["days"][number]): string {
  return day.kind === "crew" && day.person === null ? ctx.word("day_of_crew", { crew: day.name }) : ctx.word("day_of", { person: day.name });
}

/** Under the head's button, over the cards. */
function hang(head: HTMLElement, button: HTMLElement): (panel: HTMLElement) => void {
  return (panel) => {
    const by = button.getBoundingClientRect(), over = head.getBoundingClientRect();
    panel.style.top = `${by.bottom + 4}px`;
    panel.style.left = `${by.left}px`;
    panel.style.width = `${over.width - 2 * (by.left - over.left)}px`;
    panel.style.maxHeight = `${Math.min(0.65 * window.innerHeight, window.innerHeight - by.bottom - 8)}px`;
  };
}

interface Part { key: string; name: string; share: number | null; faded: boolean }

/** The mix's split as one bar, and under it its parts by name. */
function mixSplit(): { node: HTMLElement; draw(shown: Part[]): void } {
  const node = el("div", "th-mixed"), split = el("span", "th-split"), parts = el("ul", "th-parts");
  let legend = new Map<string, { node: HTMLElement }>();
  split.setAttribute("aria-hidden", "true");
  node.append(split, parts);
  function draw(shown: Part[]): void {
    const said = wholes(shown.map((p) => ({ share: p.share ?? 0 }))).parts;
    legend = keyed(parts, shown, (p) => p.key, legend, () => {
      const li = el("li");
      li.append(el("span", "th-part"), " ", el("b"));
      return { node: li };
    });
    shown.forEach((p, i) => {
      const li = legend.get(p.key)!.node;
      li.className = hueOf(i);
      setText(li.querySelector(".th-part")!, p.name);
      setText(li.querySelector("b")!, p.share === null ? "" : `${said[i]}%`);
    });
    split.replaceChildren(...shown.flatMap((p, i) => {
      if (p.share === null) return [];
      const seg = el("span", `${hueOf(i)}${p.faded ? " faded" : ""}`);
      seg.style.width = `${(p.share / WHOLE) * 100}%`;
      return [seg];
    }));
  }
  return { node, draw };
}

export function dayEntry(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "th th-head");
  const what = el("div", "th-what"), mixed = mixSplit(), one = headJob(ctx);
  const state = el("p", "th-says");
  const first = el("button", "quiet-button to-day first"), mix = el("button", "quiet-button th-mix"), edit = el("button", "quiet-button to-day th-edit");
  const mixSays = el("span", "th-mixsays"), mixName = el("span", "th-name"), after = el("small", "th-after"), offer = el("span", "offer-both"), draft = el("span", "hands-draft");
  let owner = "", on = "";
  for (const b of [first, mix, edit]) b.type = "button";
  first.append(offer, " ", draft);
  mixSays.append(mixName, after);
  mix.append(mixSays, el("span", "tq-chev"));
  first.addEventListener("click", () => { open(owner, ""); });
  edit.addEventListener("click", () => { open(owner, on); });
  const mixes = mixList(ctx, drafts, mix, { edit: open, place: hang(node, mix), className: "tq-drop" });
  what.append(mixed.node, one.node);
  node.append(what, first, mixes.node, edit, state, mixes.said);

  /** Under one job nothing is idle, and the button says that the mix comes after. */
  function drawState(says: DaySays, alone: boolean, full: string): void {
    const said = [["hands-then", alone ? "" : says.then], ["hands-draft", says.mix ? says.draft : ""], [says.stands ? "hands-idle idle-said" : "hands-idle", alone ? "" : says.idle], ["day-over", says.over], ["hands-status", says.stopped], ["hands-wasted", full]] as const;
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
      on = runs?.mix ?? "";
      first.hidden = says.mix !== null;
      mix.hidden = edit.hidden = says.mix === null;
      setText(offer, ctx.word("new_mix"));
      setText(draft, says.draft);
      const alone = hasHands(view) !== undefined, by = alone ? null : ruled(ctx, view, day);
      what.classList.toggle("one", alone);
      setText(after, alone && runs ? afterJob(ctx, view, day) : "");
      after.hidden = after.textContent === "";
      if (by) {
        sayRuled(mixName, by);
        mix.setAttribute("aria-label", `${ctx.word("heading/which_mix")}: ${by.name}${by.rule}`);
      } else named(ctx, mix, mixName, runs?.name ?? "");
      if (!after.hidden) mix.setAttribute("aria-label", `${ctx.word("heading/which_mix")}: ${runs!.name}, ${after.textContent}`);
      setText(edit, ctx.word("edit"));
      edit.setAttribute("aria-label", `${ctx.word("edit")}: ${runs?.name ?? ""}`);
      node.classList.toggle("waits", says.waits);
      node.classList.toggle("greyed", says.stopped !== "");
      edit.classList.toggle("glow", says.stopped !== "");
      mixed.draw(says.mix === null
        ? says.parts.map((name, i) => ({ key: `${i} ${name}`, name, share: null, faded: false }))
        : (runs?.parts ?? []).map((p, i) => ({ key: JSON.stringify(refOf(p)), name: nameOf(view, runs!, refOf(p)), share: p.share, faded: says.mix!.parts[i]?.faded ?? false })));
      const full = firstFull(view);
      drawState(says, alone, full ? ctx.word("hands_wasted", { item: full.name }) : "");
      one.draw(view);
      mixes.draw(view, owner);
      if (mix.hidden || node.hidden) mixes.shut();
    },
  };
}
