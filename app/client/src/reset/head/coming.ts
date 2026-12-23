// The countdown to the next new thing: when it comes and never what it is. Plain text, as today's page has it, with nothing to tap.
import { el, setText } from "../../ui/dom";
import { ticking } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

/** In the opening there is always more to come, so the line stays where nobody can say when. */
export class ComingLine {
  readonly node = el("p", "coming-line");

  constructor(private readonly ctx: ScreenContext) {
    this.node.hidden = true;
  }

  /** `whole`: a scene has the goal alone. */
  draw(view: View, whole: boolean): void {
    const { coming } = view, { ctx } = this;
    this.node.hidden = !whole || coming === null && view.opened === null;
    if (this.node.hidden) return;
    setText(this.node, coming === null ? ctx.word("coming_later") : `${ctx.word(coming.later ? "coming_later" : "coming_new")} · ${ctx.word("goal_in", { d: ticking(Math.max(0, coming.at - ctx.now())) })}`);
  }
}
