// The sheet of days: every day of the chronicle by its number, the marked one framed. It opens at its end.
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { BookPage } from "./kept";
import { opens } from "../sound/press";

export interface Days {
  readonly node: HTMLElement;
  draw(pages: readonly BookPage[], marked: string | null): void;
  /** The day in hand, or else the last, is brought into the sheet's sight. */
  reveal(): void;
}

export function days(go: (page: string) => void): Days {
  const node = el("div", "bf-index"), list = el("ol", "bf-days");
  node.append(list);
  let rows = new Map<string, { node: HTMLElement; button: HTMLButtonElement }>();
  return {
    node,
    draw: (pages, marked) => {
      rows = keyed(list, [...pages], (p) => p.page, rows, (p) => {
        const item = el("li"), button = el("button", "bf-day");
        button.type = "button";
        button.dataset["page"] = p.page;
        opens(button);
        button.addEventListener("click", () => { tapFeedback(); go(p.page); });
        item.append(button);
        return { node: item, button };
      });
      for (const p of pages) {
        const { button } = rows.get(p.page)!;
        setText(button, String(p.day_number));
        button.setAttribute("aria-label", p.title);
        button.setAttribute("aria-pressed", String(p.page === marked));
      }
    },
    reveal: () => {
      node.scrollTop = node.scrollHeight;
      list.querySelector('[aria-pressed="true"]')?.scrollIntoView({ block: "nearest" });
    },
  };
}
