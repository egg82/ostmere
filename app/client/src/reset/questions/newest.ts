// The home screen's part: what the last answer took, the newest question, and the way to all of them.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { named } from "../talk/leads";
import { givenNode } from "./given";
import { questionRow } from "./waiting";

/** The places the question names, to tap from here (SC1): its row is a button as a whole, so they stand under it. */
function placesNamed(ctx: ScreenContext, q: Wire["Question"], view: View): HTMLElement[] {
  const ids = new Set(q.links.filter((l) => l.to === "place").map((l) => l.id));
  const ways = view.places.filter((p) => ids.has(p.place)).map((p) => named(ctx, view, "place", p.place, p.name)).filter((w) => typeof w !== "string");
  if (ways.length === 0) return [];
  const node = el("div", "question-places");
  node.append(...ways);
  return [node];
}

export class Newest {
  readonly node = el("div", "newest");

  constructor(private readonly ctx: ScreenContext) {}

  draw(view: View): void {
    const { ctx } = this;
    const newest = view.questions.at(-1);
    const rows: HTMLElement[] = givenNode(ctx);
    if (newest) rows.push(questionRow(ctx, newest, view), ...placesNamed(ctx, newest, view), ...ctx.notes.beside(ctx, view, "question", newest.question));
    if (view.questions.length > 1) {
      const all = el("button", "quiet-button all-waiting", ctx.word("heading/waiting"));
      all.type = "button";
      all.append(" ", el("b", "", String(view.questions.length)));
      all.addEventListener("click", () => ctx.asking.openList());
      rows.push(all);
    }
    this.node.replaceChildren(...rows);
  }
}
