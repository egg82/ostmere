// The people's part: a face and a name each, the new ones first. A phone has it in the page's place until one is pressed;
// a wide screen keeps it beside the page that is open (css/book.css).
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { BookPage, Kept } from "./kept";
import { faceOf } from "./leaf";
import { opens } from "../sound/press";

export interface Faces {
  readonly node: HTMLElement;
  draw(view: View): void;
}

function person(ctx: ScreenContext, view: View, page: BookPage, open: (page: string) => void) {
  const node = el("li"), button = el("button", "book-row");
  button.type = "button";
  button.dataset["page"] = page.page;
  opens(button);
  button.addEventListener("click", () => { tapFeedback(); open(page.page); });
  const name = el("span", "row-title"), isNew = el("span", "book-new");
  button.append(faceOf(ctx, view, page.person!, page.title), name, " ", isNew);
  node.append(button);
  return { node, button, name, isNew };
}

/** A name that doesn't fit its column gets smaller letters, down to their size at 1. */
function fit(name: HTMLElement): void {
  name.style.fontSize = "";
  const room = name.clientWidth, wide = name.scrollWidth;
  if (room === 0 || wide <= room) return;
  const full = parseFloat(getComputedStyle(name).fontSize), ts = Number(document.documentElement.style.getPropertyValue("--ts")) || 1;
  name.style.fontSize = `${Math.max(full / ts, Math.floor((10 * full * room) / (wide + 1)) / 10)}px`;
}

export function faces(ctx: ScreenContext, kept: Kept, open: (page: string) => void): Faces {
  const node = el("div", "bf-index bf-faces"), list = el("ul", "bf-people");
  node.append(list);
  let rows = new Map<string, ReturnType<typeof person>>();
  const fitAll = (): void => { for (const row of rows.values()) fit(row.name); };
  // shown, or wider or narrower with the window or the text's size
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(fitAll).observe(list);
  return {
    node,
    draw: (view) => {
      const pages = kept.chapter()!.pages, unread = new Set(kept.unread(view));
      const order = [...pages.filter((p) => unread.has(p.page)).reverse(), ...pages.filter((p) => !unread.has(p.page))];
      rows = keyed(list, order, (p) => p.page, rows, (p) => person(ctx, view, p, open));
      for (const p of order) {
        const { button, name, isNew } = rows.get(p.page)!;
        setText(name, p.title);
        setText(isNew, unread.has(p.page) ? ctx.word("new_entry") : "");
        button.classList.toggle("new", unread.has(p.page));
        button.setAttribute("aria-pressed", String(p.page === kept.page));
      }
      fitAll();
    },
  };
}
