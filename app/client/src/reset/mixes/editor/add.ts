// The jobs and mixes to add, as tiles over the foot. They stay until "Add job" is pressed again.
import type { Wire } from "../../../api/reset";
import { el, keyed, setText } from "../../../ui/dom";
import { wide } from "../../frame/scroll";
import { itemsRate, underWritten } from "../../shell/amounts";
import { shortBy } from "../../work/facts";
import type { ScreenContext, View } from "../../shell/screen";
import { heldAt } from "../../shell/amounts";
import { keyOf, type Ref } from "../shares";

/** `hour`: what an hour of a job that never ends takes and makes, under "Add job". */
export interface Offer { ref: Ref; name: string; hour?: Wire["Card"]["hour"] }

type Store = View["stores"][number];

const fullNow = (ctx: ScreenContext, s: Store | undefined): boolean => !!s?.now && s.cap !== null && heldAt(s.now, ctx.now()) >= s.cap;

function rateOf(name: string, n: string): HTMLElement {
  const said = el("span");
  said.append(`${name} `, el("b", "", n));
  return said;
}

/** Whether the tiles are up as a person or a mix is picked. Null: the next draw says, which has them up where the mix is new and empty
 * (827): on a wide page always, on a phone on "New mix" alone. */
export const byItself = (mix?: string): false | null => (wide() || mix === "" ? null : false);

/** What an hour takes, red where the store holds less, then what it makes. */
function figures(ctx: ScreenContext, view: View, hour: Wire["Card"]["hour"]): HTMLElement[] {
  if (!hour) return [];
  const taken = hour.price.filter((p) => !underWritten(p.need_units)).map((p) => {
    const said = rateOf(p.name, `\u2212${itemsRate(p.need_units)}`);
    said.classList.toggle("short", shortBy(p) > 0);
    return said;
  });
  const made = hour.makes.flatMap((m) => {
    if (fullNow(ctx, view.stores.find((s) => s.store === m.store))) {
      const said = el("span");
      said.append(`${m.name} `, el("span", "tile-mark full", ctx.word("full")));
      return [said];
    }
    return underWritten(m.units) ? [] : [rateOf(m.name, `+${itemsRate(m.units)}`)];
  });
  return [...taken, ...made];
}

export function addTiles(ctx: ScreenContext, add: (r: Ref) => void, opener: () => HTMLElement): { node: HTMLElement; draw(view: View, offers: readonly Offer[] | null): void } {
  const node = el("section", "mt-offer");
  const groups = (["card", "mix"] as const).map((kind) => {
    const title = el("h2", "group-title"), heading = el("span"), note = el("small", "group-note"), tiles = el("div", "mix-tiles");
    title.append(heading, " ", note);
    node.append(title, tiles);
    return { kind, title, heading, note, tiles, made: new Map<string, { node: HTMLElement }>() };
  });
  const tile = (ref: Ref): { node: HTMLElement } => {
    const button = el("button", "mix-tile");
    button.type = "button";
    button.dataset["part"] = keyOf(ref);
    button.append(el("span", "tile-name"), " ", el("span", "tile-hour"));
    button.addEventListener("click", () => { add(ref); });
    return { node: button };
  };
  return {
    node,
    draw: (view, offers) => {
      const held = node.contains(document.activeElement);
      node.hidden = offers === null || offers.length === 0;
      node.setAttribute("aria-label", ctx.word("add_job"));
      for (const g of groups) {
        const mine = (offers ?? []).filter((o) => o.ref.kind === g.kind);
        g.title.hidden = mine.length === 0;
        setText(g.heading, ctx.word(g.kind === "card" ? "heading/rule_jobs" : "heading/rule_mixes"));
        g.note.hidden = !mine.some((o) => o.hour);
        setText(g.note, ctx.word("jobs_hour"));
        g.made = keyed(g.tiles, mine, (o) => keyOf(o.ref), g.made, (o) => tile(o.ref));
        for (const o of mine) {
          const button = g.made.get(keyOf(o.ref))!.node;
          setText(button.querySelector(".tile-name")!, o.name);
          button.querySelector(".tile-hour")!.replaceChildren(...figures(ctx, view, o.hour ?? null));
        }
      }
      // the job picked is off the list: the keyboard goes back to what opened it (SC69)
      if (held && (node.hidden || !node.contains(document.activeElement))) opener().focus({ preventScroll: true });
    },
  };
}
