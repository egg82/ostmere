// One page open over the front, with Back and Next under it. A page is read by being drawn here.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { Kept } from "./kept";
import { leaf, leafKey } from "./leaf";

export interface Over {
  readonly node: HTMLElement;
  /** False: no page is open, or the one that was is gone from the Book. */
  draw(view: View): boolean;
}

function button(cls: string, on: () => void): HTMLButtonElement {
  const node = el("button", cls);
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); on(); });
  return node;
}

export function over(ctx: ScreenContext, kept: Kept, back: () => void, turn: () => void): Over {
  const node = el("div", "book-open");
  const holder = el("div");
  const bar = el("div", "book-bar");
  const out = button("quiet-button", back), next = button("main-button", turn);
  bar.append(out, next);
  node.append(holder, bar);
  let drawn = "";
  /** It was new as it was opened, which the page goes on saying while it is up. */
  let fresh = { page: "", was: false };
  return {
    node,
    draw: (view) => {
      const found = kept.page === null ? null : kept.find(kept.page);
      if (!found) {
        kept.page = null;
        drawn = "";
        fresh = { page: "", was: false };
        return false;
      }
      const { chapter } = found;
      let { page } = found;
      const day = chapter.part === "happened" ? kept.days.get(page.page) : undefined;
      if (chapter.part === "happened") {
        node.setAttribute("aria-busy", String(!day && !kept.daysLost.has(page.page)));
        page = { ...page, lines: day ?? [] };
      } else node.removeAttribute("aria-busy");
      if (fresh.page !== page.page) fresh = { page: page.page, was: kept.unread(view).includes(page.page) };
      kept.read(view, page.page);
      const key = leafKey(view, page);
      if (key !== drawn) {
        drawn = key;
        holder.replaceChildren(leaf(ctx, view, chapter.part, page, fresh.was).node);
      }
      setText(out, ctx.word("back"));
      setText(next, ctx.word("next"));
      next.hidden = kept.next(view, page.page) === null;
      return true;
    },
  };
}
