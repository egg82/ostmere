// An answer that can still be changed, for the page of the person or place it is about (SC20): how things stand, what each change
// costs and what ends the chance. "Change" opens the question's own page, where nothing is paid without the confirm.
import type { Wire } from "../../api/reset";
import { el, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { caseOf, costLine, whyNot } from "./says";

/** The ones for one page: a person's, or a place's own. */
export function changeableOn(view: View, on: { person: string } | { place: string }): Wire["Changeable"][] {
  return view.changeable.filter((c) => ("person" in on ? c.person === on.person : c.person === null && c.place === on.place));
}

export function changeableCard(ctx: ScreenContext, c: Wire["Changeable"]): HTMLElement {
  const node = el("section", "changeable");
  node.append(...c.paragraphs.map((t) => el("p", "", t)));
  const now = c.answers.find((a) => a.stands);
  if (now) node.append(el("p", "stands", ctx.word("answered", { answer: now.button })));
  const others = el("ul", "changes");
  for (const a of c.answers.filter((x) => !x.stands && caseOf(x) !== "hidden")) {
    const row = el("li");
    row.append(el("b", "", a.button), " ", el("span", "", costLine(ctx, a, true)), ...whyNot(ctx, a));
    others.append(row);
  }
  const change = el("button", "quiet-button", ctx.word("change_answer"));
  change.type = "button";
  change.addEventListener("click", () => { tapFeedback(); ctx.asking.open(c.question); });
  node.append(others, el("p", "leave", ctx.word("change_until", { when: c.until })), change);
  return node;
}
