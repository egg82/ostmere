// The home screen's part: what the last answer took, the newest question, and the way to all of them.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { givenNode } from "./given";
import { questionRow } from "./waiting";

export class Newest {
  readonly node = el("div", "newest");

  constructor(private readonly ctx: ScreenContext) {}

  draw(view: View): void {
    const { ctx } = this;
    const newest = view.questions.at(-1);
    const rows: HTMLElement[] = givenNode(ctx);
    if (newest) rows.push(questionRow(ctx, newest, view), ...ctx.notes.beside(ctx, view, "question", newest.question));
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
