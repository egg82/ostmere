// The goal: one line, opened in full on a tap if it doesn't fit, and the way to the place or card it waits on (SC44).
import { el, setText } from "../../ui/dom";
import { fill } from "../places/townsrow";
import type { ScreenContext, View, Where } from "../shell/screen";
import { pageOf } from "../talk/leads";

interface Way { to: Where; words: string }

export class GoalLine {
  readonly node = el("div", "goal-bar");
  private readonly label = el("span", "heard-only");
  private readonly text = el("span", "goal-text");
  /** "1/3" for each count the story waits on. */
  private readonly count = el("span", "goal-count");
  private line: HTMLElement = el("p", "goal-line");
  private readonly ways = el("div", "goal-ways");
  private to: Way[] = [];
  private long = false;
  private open = false;

  constructor(private readonly ctx: ScreenContext) {
    this.line.append(this.label, this.text, this.count);
    this.node.append(this.line, this.ways);
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => this.fit()).observe(this.node);
    if ("fonts" in document) void document.fonts.ready.then(() => this.fit());
  }

  /** `leads`: the player can go to what it names from here. */
  draw(view: View, leads: boolean): void {
    this.node.hidden = view.goal === null;
    const text = view.goal?.text ?? "";
    if (this.text.textContent !== text) this.open = false;
    setText(this.label, `${this.ctx.word("heading/goal")}: `);
    setText(this.text, text);
    setText(this.count, view.goal?.tallies.map((c) => `${c.have}/${c.of}`).join(" ") ?? "");
    this.to = leads && view.goal ? view.goal.links.flatMap((l) => way(view, l)) : [];
    this.fit();
  }

  private fit(): void {
    this.node.classList.remove("open");
    this.long = this.text.scrollWidth > this.text.clientWidth;
    this.arrange();
  }

  private arrange(): void {
    const opens = this.long || this.to.length > 1;
    this.open &&= opens;
    this.node.classList.toggle("open", this.open);
    const tag = opens || this.to.length > 0 ? "button" : "p";
    if (this.line.tagName.toLowerCase() !== tag) this.remake(tag);
    this.line.classList.toggle("goes", !opens && this.to.length > 0);
    if (opens) this.line.setAttribute("aria-expanded", String(this.open));
    else this.line.removeAttribute("aria-expanded");
    const apart = opens && (this.open || this.to.length === 1);
    fill(this.ways, [apart, this.open, this.to], () => (apart ? this.to.map((w) => this.wayNode(w)) : []));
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
    if (this.long || this.to.length > 1) { this.open = !this.open; this.arrange(); }
    else if (this.to[0]) this.ctx.goTo(this.to[0].to);
  }

  private wayNode(w: Way): HTMLElement {
    const node = el("button", "goal-way");
    node.type = "button";
    node.append(el("span", this.open ? "" : "heard-only", w.words));
    node.addEventListener("click", () => this.ctx.goTo(w.to));
    return node;
  }
}

/** A link to what isn't on any page leads nowhere. */
function way(view: View, link: NonNullable<View["goal"]>["links"][number]): Way[] {
  const to = pageOf(view, link);
  return to ? [{ to, words: link.words }] : [];
}
