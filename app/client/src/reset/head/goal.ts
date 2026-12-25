// The goal: one line, opened in full on a tap if it doesn't fit, and the way to what it leads to (SC44).
import { el, setText } from "../../ui/dom";
import { fill } from "../places/townsrow";
import type { ScreenContext, View } from "../shell/screen";
import { leads } from "../talk/leads";

export class GoalLine {
  readonly node = el("div", "goal-bar");
  private readonly label = el("span", "heard-only");
  private readonly text = el("span", "goal-text");
  /** "1/3" for each count the story waits on. */
  private readonly count = el("span", "goal-count");
  private line: HTMLElement = el("p", "goal-line");
  private readonly ways = el("div", "goal-ways");
  private go: (() => void) | null = null;
  private led: NonNullable<View["goal"]>["leads"] = null;
  private long = false;
  private open = false;

  constructor(private readonly ctx: ScreenContext) {
    this.line.append(this.label, this.text, this.count);
    this.node.append(this.line, this.ways);
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => this.fit()).observe(this.node);
    if ("fonts" in document) void document.fonts.ready.then(() => this.fit());
  }

  /** `whole`: the player can go to what it leads to from here. */
  draw(view: View, whole: boolean): void {
    this.node.hidden = view.goal === null;
    const text = view.goal?.text ?? "";
    if (this.text.textContent !== text) this.open = false;
    setText(this.label, `${this.ctx.word("heading/goal")}: `);
    setText(this.text, text);
    setText(this.count, view.goal?.tallies.map((c) => `${c.have}/${c.of}`).join(" ") ?? "");
    this.led = view.goal?.leads ?? null;
    this.go = whole && this.led ? leads(this.ctx, view, this.led) : null;
    this.fit();
  }

  private fit(): void {
    this.node.classList.remove("open");
    this.long = this.text.scrollWidth > this.text.clientWidth;
    this.arrange();
  }

  private arrange(): void {
    this.open &&= this.long;
    this.node.classList.toggle("open", this.open);
    const tag = this.long || this.go ? "button" : "p";
    if (this.line.tagName.toLowerCase() !== tag) this.remake(tag);
    this.line.classList.toggle("goes", !this.long && this.go !== null);
    if (this.long) this.line.setAttribute("aria-expanded", String(this.open));
    else this.line.removeAttribute("aria-expanded");
    // one that is too long for its line opens on a tap, so its arrow is a button of its own
    const go = this.long ? this.go : null;
    fill(this.ways, [go && this.led, this.text.textContent], () => (go ? [this.wayNode(go)] : []));
  }

  private remake(tag: "button" | "p"): void {
    const line = el(tag, "goal-line");
    line.setAttribute("type", "button");
    line.append(this.label, this.text, this.count);
    line.addEventListener("click", () => this.tapped());
    this.line.replaceWith(line);
    this.line = line;
  }

  private tapped(): void {
    if (this.long) { this.open = !this.open; this.arrange(); }
    else this.go?.();
  }

  private wayNode(go: () => void): HTMLElement {
    const node = el("button", "goal-way");
    node.type = "button";
    node.setAttribute("aria-label", this.text.textContent ?? "");
    node.addEventListener("click", go);
    return node;
  }
}
