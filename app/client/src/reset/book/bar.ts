// The Book's way on. A phone has it in one bar over its tabs: back and on, with the sheet of days between them in the
// chronicle, and "Next new" at the far end while a page is new. A wide screen has "Next new" under the parts and the
// rest under what it turns (css/book.css).
import { el, setText, tapFeedback } from "../../ui/dom";
import { closes } from "../sound/press";
import type { ScreenContext } from "../shell/screen";

export interface Way {
  /** Null: there is none, and its button is away. */
  readonly back: (() => void) | null;
  /** Null with `back` given: the arrow is dim. */
  readonly on?: (() => void) | null;
}

export type BarShows =
  | { readonly kind: "days"; readonly back: (() => void) | null; readonly on: (() => void) | null; readonly sheet: () => void; readonly open: boolean }
  | { readonly kind: "turns"; readonly back: (() => void) | null; readonly on: (() => void) | null; readonly at: string }
  | { readonly kind: "page"; readonly back: (() => void) | null; readonly to: string }
  | null;

function button(cls: string, on: () => void): HTMLButtonElement {
  const node = el("button", cls);
  node.type = "button";
  node.addEventListener("click", () => { if (node.getAttribute("aria-disabled") === "true") return; tapFeedback(); on(); });
  return node;
}

function mark(way: string): HTMLElement {
  const node = el("span", `bf-mark ${way}`);
  node.setAttribute("aria-hidden", "true");
  return node;
}

export function bar(ctx: ScreenContext, nextNew: () => void): { readonly node: HTMLElement; draw(shows: BarShows, more: boolean): void } {
  const node = el("div", "bf-bar"), way = el("div", "bf-way");
  let now: BarShows = null;
  const out = closes(button("quiet-button bf-back", () => { now?.back?.(); }));
  const outName = el("span");
  out.append(mark("bf-left"), outName);
  const back = closes(button("quiet-button bf-turn", () => { now?.back?.(); }));
  back.append(mark("bf-left"));
  const on = button("quiet-button bf-turn", () => { if (now && now.kind !== "page") now.on?.(); });
  on.append(mark("bf-right"));
  const which = button("quiet-button bf-which", () => { if (now?.kind === "days") now.sheet(); });
  const days = el("span"), fold = mark("bf-down");
  which.append(days, fold);
  const at = el("span", "bf-at");
  const next = button("quiet-button bf-next", nextNew);
  way.append(out, back, which, at, on);
  node.append(way, next);
  return {
    node,
    draw: (shows, more) => {
      now = shows;
      const turns = shows !== null && shows.kind !== "page";
      out.hidden = shows?.kind !== "page" || shows.back === null;
      back.hidden = on.hidden = !turns;
      which.hidden = shows?.kind !== "days";
      at.hidden = shows?.kind !== "turns";
      next.hidden = !more;
      way.hidden = out.hidden && !turns;
      node.hidden = way.hidden && !more;
      setText(next, ctx.word("book_next_new"));
      back.setAttribute("aria-label", ctx.word("back"));
      on.setAttribute("aria-label", ctx.word("next"));
      back.setAttribute("aria-disabled", String(shows?.back === null));
      on.setAttribute("aria-disabled", String(turns && shows.on === null));
      if (shows?.kind === "page") setText(outName, shows.to);
      if (shows?.kind === "turns") setText(at, shows.at);
      if (shows?.kind === "days") {
        setText(days, ctx.word("book_days"));
        fold.className = shows.open ? "bf-mark bf-down" : "bf-mark bf-up";
        which.setAttribute("aria-expanded", String(shows.open));
      }
    },
  };
}
