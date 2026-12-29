// The goal, always whole, and the way to what it leads to (SC44).
import { el, setText } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { leads } from "../talk/leads";
import { opens } from "../sound/press";

export class GoalLine {
  readonly node = el("div", "goal-bar");
  private readonly label = el("span", "heard-only");
  private readonly text = el("span", "goal-text");
  /** "1/3" for each count the story waits on. */
  private readonly count = el("span", "goal-count");
  private line: HTMLElement = el("p", "goal-line");
  private go: (() => void) | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.line.append(this.label, this.text, this.count);
    this.node.append(this.line);
  }

  /** `whole`: the player can go to what it leads to from here. */
  draw(view: View, whole: boolean): void {
    this.node.hidden = view.goal === null;
    setText(this.label, `${this.ctx.word("heading/goal")}: `);
    setText(this.text, view.goal?.text ?? "");
    setText(this.count, view.goal?.tallies.map((c) => `${c.have}/${c.of}`).join(" ") ?? "");
    this.go = whole && view.goal?.leads ? leads(this.ctx, view, view.goal.leads) : null;
    const tag = this.go ? "button" : "p";
    if (this.line.tagName.toLowerCase() !== tag) this.remake(tag);
    this.line.classList.toggle("goes", this.go !== null);
  }

  private remake(tag: "button" | "p"): void {
    const line = el(tag, "goal-line");
    line.setAttribute("type", "button");
    opens(line);
    line.append(this.label, this.text, this.count);
    line.addEventListener("click", () => this.go?.());
    this.line.replaceWith(line);
    this.line = line;
  }
}
