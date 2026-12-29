// The days a person spoke, by number. A day pressed opens what they said on it, with the way to the whole day; pressed
// again it closes.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { BookPage, Kept } from "./kept";
import { written } from "./leaf";
import { lost } from "./lost";
import { opens } from "../sound/press";

type Theirs = Pick<BookPage, "page" | "day_ids"> & { readonly person: string };

export function theirDays(ctx: ScreenContext, kept: Kept, of: Theirs): { readonly node: HTMLElement; draw(view: View): void } {
  const node = el("div"), list = el("div", "bf-days"), said = el("div", "bf-said"), lines = el("div");
  const all = el("button", "quiet-button");
  all.type = "button";
  const missed = lost(ctx, () => { const day = open(); if (day !== null) ask(day); });
  said.append(lines, missed.node, all);
  node.append(list, said);
  let view: View | null = null, drawn = "";
  opens(all);
  const open = (): string | null => (kept.said?.of === of.page ? kept.said.day : null);
  const number = (day: string): string => String(kept.find(day)?.page.day_number ?? "");
  all.addEventListener("click", () => { tapFeedback(); const day = open(); if (day !== null) ctx.goTo({ page: "book", id: day }); });
  const buttons = of.day_ids.map((day) => {
    const button = el("button", "bf-day", number(day));
    button.type = "button";
    button.dataset["page"] = day;
    button.setAttribute("aria-label", kept.find(day)?.page.title ?? "");
    button.addEventListener("click", () => {
      tapFeedback();
      kept.said = open() === day ? null : { of: of.page, day };
      show();
      if (kept.said) ask(day, () => { said.scrollIntoView({ block: "nearest" }); });
    });
    return button;
  });
  list.append(...buttons);

  function ask(day: string, then?: () => void): void {
    if (kept.isWhole(day)) { then?.(); return; }
    void kept.fetchDay(day).then(() => {
      if (!node.isConnected) return;
      show();
      then?.();
    });
    show();
  }

  function show(): void {
    const day = open();
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset["page"] === day));
      button.setAttribute("aria-expanded", String(button.dataset["page"] === day));
    }
    said.hidden = day === null;
    if (day === null || !view) return;
    const theirs = (kept.days.get(day) ?? []).filter((l) => l.person === of.person);
    const key = JSON.stringify([day, theirs]);
    if (key !== drawn) {
      drawn = key;
      lines.replaceChildren(...theirs.map((l) => written(ctx, view!, { ...l, name: null }, "chron-text")));
    }
    missed.show(kept.daysLost.has(day));
    setText(all, ctx.word("day_all", { n: number(day) }));
  }

  return {
    node,
    draw: (now) => {
      view = now;
      show();
      const day = open();
      if (day !== null && !kept.daysLost.has(day)) ask(day);   // today can get a line at any time
    },
  };
}
