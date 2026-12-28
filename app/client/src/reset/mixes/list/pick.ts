// What a head has of a mix, on Tasks and on a day's page: its split, its name, which is the list of mixes, and Edit beside it.
import { el, keyed, setText } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { hueOf } from "../bar";
import type { Drafts } from "../drafts";
import { named } from "../hands";
import { stoppedSaid } from "../says";
import { nameOf, stalled } from "../facts";
import { refOf, wholes, WHOLE } from "../shares";
import { mixList, sayRuled, type MixList, type Ruled } from "./list";
import { personOf, placesOf, type Place } from "./places";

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

export interface Part { key: string; name: string; share: number | null; faded: boolean }

/** The mix's split as one bar, and under it its parts by name. */
export function mixSplit(): { node: HTMLElement; draw(shown: Part[]): void } {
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

export function partsOf(view: View, mix: View["mixes"][number] | undefined, faded: (at: number) => boolean): Part[] {
  return (mix?.parts ?? []).map((p, i) => ({ key: JSON.stringify(refOf(p)), name: nameOf(view, mix!, refOf(p)), share: p.share, faded: faded(i) }));
}

/** `by` is the rule that runs it, and `after` what it comes after: each may be empty. */
interface Drawn { owner: string; mix: View["mixes"][number] | undefined; by: Ruled | null; after: string; place?: Place | undefined }

export interface MixPick { mix: HTMLButtonElement; edit: HTMLButtonElement; list: MixList; draw(view: View, shown: Drawn): void }

/** `box` is the head that holds the two buttons: the list opens to its width. The list is drawn by the head itself. */
export function mixPick(ctx: ScreenContext, drafts: Drafts, box: HTMLElement, open: (owner: string, mix: string) => void): MixPick {
  const mix = el("button", "quiet-button th-mix"), edit = el("button", "quiet-button to-day th-edit");
  const mixSays = el("span", "th-mixsays"), mixName = el("span", "th-name"), after = el("small", "th-after");
  let owner = "", on = "";
  mix.type = edit.type = "button";
  mixSays.append(mixName, after);
  mix.append(mixSays, el("span", "tq-chev"));
  edit.addEventListener("click", () => { open(owner, on); });
  const list = mixList(ctx, drafts, mix, { edit: open, place: hang(box, mix), className: "tq-drop" });
  return {
    mix,
    edit,
    list,
    draw: (view, shown) => {
      owner = shown.place?.id ?? shown.owner;
      const name = shown.mix?.name ?? shown.place?.name ?? "", by = shown.by;
      on = shown.mix?.mix ?? shown.place?.edit ?? "";
      setText(after, shown.after);
      after.hidden = shown.after === "";
      if (by) {
        sayRuled(mixName, by);
        mix.setAttribute("aria-label", `${ctx.word("heading/which_mix")}: ${by.name}${by.rule}`);
      } else named(ctx, mix, mixName, name);
      if (!after.hidden) mix.setAttribute("aria-label", `${ctx.word("heading/which_mix")}: ${name}, ${shown.after}`);
      setText(edit, ctx.word("edit"));
      edit.setAttribute("aria-label", `${ctx.word("edit")}: ${name}`);
    },
  };
}

/** The same head for one mix of anybody's day, where nothing else is said with it: the Otherwise row of a day's page (SC75). */
export function mixEntry(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix: string) => void): { node: HTMLElement; shut(): void; draw(view: View, owner: string, mix: string): void } {
  const node = el("div", "th th-head"), split = mixSplit();
  const picked = mixPick(ctx, drafts, node, open);
  const bar = split.node.firstElementChild as HTMLElement, anything = el("small", "th-after");
  split.node.append(anything);
  node.append(split.node, picked.list.node, picked.edit, picked.list.said);   // in Tasks' order
  return {
    node,
    shut: () => { picked.list.shut(); },
    draw: (view, owner, id) => {
      const day = view.days.find((d) => d.owner === owner), mix = view.mixes.find((m) => m.mix === id);
      // with no mix of their own there, it is what is done where they are
      const who = personOf(view, day), at = who?.in_group;
      const place = mix || !at ? undefined : placesOf(view, who, day).find((p) => p.on) ?? { id: at.owner, name: at.name ?? "", on: true, mix: undefined, edit: null };
      const does = mix ?? place?.mix;
      const still = stalled(ctx, view, place ? view.days.find((d) => d.owner === place.id) : day, does?.parts ?? []), stopped = stoppedSaid(ctx, mix) !== "";
      node.classList.toggle("greyed", stopped);
      picked.edit.classList.toggle("glow", stopped);
      split.draw(partsOf(view, does, (i) => still[i]!));
      // a town mix with nothing set has no split: it says what it does, as its row in the list does
      const open = !does?.parts.length && view.days.find((d) => d.owner === (place?.id ?? owner))?.kind === "town_mix";
      bar.hidden = !does?.parts.length;   // a crew with none has no words for it either
      anything.hidden = !open;
      setText(anything, ctx.word("town_open"));
      // a town mix has Edit with nothing set in it too: setting something is what it is for
      picked.edit.hidden = !mix && (place?.edit ?? null) === null && day?.kind !== "town_mix";
      picked.draw(view, { owner, mix, by: null, after: "", place });
      picked.list.draw(view, owner);
    },
  };
}
