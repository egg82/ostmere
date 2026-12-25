// The countdown to the next new thing: when it comes and never what it is. Plain text, as today's page has it, with nothing to tap.
import { el, setText } from "../../ui/dom";
import { ticking } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

/** It is there beside a time alone: where nobody can say when, there is nothing to say. */
export class ComingLine {
  readonly node = el("p", "coming-line");

  constructor(private readonly ctx: ScreenContext) {
    this.node.hidden = true;
  }

  /** `whole`: a scene has the goal alone. */
  draw(view: View, whole: boolean): void {
    const { coming } = view, { ctx } = this;
    this.node.hidden = !whole || coming === null;
    if (!whole || coming === null) return;
    setText(this.node, `${ctx.word(coming.later ? "coming_later" : "coming_new")} · ${ctx.word("goal_in", { d: ticking(Math.max(0, coming.at - ctx.now())) })}`);
  }
}
