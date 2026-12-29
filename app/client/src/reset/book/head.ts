// The Book's title and its parts, each with how many of its pages are new: a row under a phone's top, a column on a wide screen.
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { Chapter, Kept, Part } from "./kept";
import { opens } from "../sound/press";

function partButton(ctx: ScreenContext, part: Part, go: (part: Part) => void) {
  const node = el("button", "book-part");
  const name = el("span", "part-name"), count = el("span", "book-count"), heard = el("span", "heard-only");
  node.type = "button";
  node.dataset["part"] = part;
  opens(node);
  node.addEventListener("click", () => { tapFeedback(); go(part); });
  node.append(name, " ", count, heard);
  return {
    node,
    draw: (chapter: Chapter, n: number, up: boolean) => {
      setText(name, chapter.title);
      setText(count, n > 0 ? String(n) : "");
      setText(heard, n > 0 ? ` ${ctx.word("new_entry")}` : "");
      node.setAttribute("aria-pressed", String(up));
    },
  };
}

export function head(ctx: ScreenContext, kept: Kept, go: (part: Part) => void): { readonly node: HTMLElement; draw(view: View): void } {
  const node = el("div", "bf-side");
  const name = el("h1", "screen-title");
  const over = el("div", "bf-over");
  const parts = el("div", "bf-parts");
  parts.setAttribute("role", "group");
  over.append(ctx.more.inBook);
  node.append(name, over, parts);
  let buttons = new Map<string, ReturnType<typeof partButton>>();
  return {
    node,
    draw: (view) => {
      setText(name, ctx.word("heading/book"));
      const up = kept.chapter();
      if (!up || !kept.book) return;
      // the long work is no part of its own: it stands in "Done" (front.ts)
      const fresh = new Set(kept.unread(view)), chapters = kept.book.chapters.filter((c) => c.part !== "long_work");
      buttons = keyed(parts, chapters, (c) => c.part, buttons, (c) => partButton(ctx, c.part, go));
      for (const c of chapters) buttons.get(c.part)!.draw(c, c.pages.filter((p) => fresh.has(p.page)).length, c === up);
    },
  };
}
