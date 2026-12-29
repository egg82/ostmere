// What stands over the cards on Tasks: what the last answer took, which is told on the tab it was given from, and the newest question, whose end has the count of all that wait and
// opens the list of them (SC16). It comes and goes only with no finger near, as the cards under it do (shell/press.ts).
import { el, only, setText } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { givenKey, givenNode } from "./given";
import { questionRow, type QuestionRow } from "./waiting";

export class Newest {
  readonly node = el("div", "newest");
  /** The new questions that have been on screen here. */
  private readonly seen = new Set<string>();
  private readonly watch: IntersectionObserver;
  private row: { node: HTMLElement; news: string[] } | null = null;
  /** What stands here, by what changes its height. */
  private stands = "";
  private since: number | null = null;
  private late: number | undefined;
  /** What was given, as it stands, and what it says. */
  private told: { says: string; nodes: HTMLElement[] } = { says: "", nodes: [] };
  private readonly top = el("div", "newest-question");
  private readonly all = el("button", "all-waiting");
  private shown: QuestionRow | null = null;

  /** `again` draws the page once more; `counted`: a new question has been seen. */
  constructor(private readonly ctx: ScreenContext, private readonly again: () => void, counted: () => void) {
    this.all.type = "button";
    this.all.setAttribute("aria-expanded", "false");   // open, the list stands in its place
    this.all.addEventListener("click", () => ctx.asking.openList());
    this.watch = new IntersectionObserver((entries) => {
      if (!this.row || !entries.some((e) => e.isIntersecting && e.target === this.row?.node)) return;
      for (const q of this.row.news) this.seen.add(q);
      counted();
    }, { threshold: 1 });
  }

  /** How many new questions haven't been on screen yet. */
  fresh(view: View): number {
    return view.questions.filter((q) => q.new && !this.seen.has(q.question)).length;
  }

  draw(view: View, tab: string): void {
    const { ctx } = this, up = tab === "work";
    const here = (ctx.asking.from ?? "work") === tab, says = JSON.stringify([here, ...givenKey(ctx)]);
    if (says !== this.told.says) this.told = { says, nodes: here ? givenNode(ctx) : [] };
    const told = this.told.nodes;
    this.node.hidden = !up && told.length === 0;
    const newest = view.questions.at(-1);
    const stands = [told.length, newest !== undefined].join();
    window.clearTimeout(this.late);
    if (up && this.node.isConnected && this.stands !== "" && stands !== this.stands) {
      this.since ??= ctx.press.now();
      const wait = ctx.press.wait(this.since);
      if (wait > 0) { this.late = window.setTimeout(this.again, wait); return; }
    }
    this.since = null;
    this.stands = up ? stands : "";
    if (this.row) this.watch.unobserve(this.row.node);
    this.row = null;
    if (up && newest) {
      if (this.shown?.node.dataset["question"] !== newest.question) this.shown = questionRow(ctx, newest.question);
      this.shown.draw(newest, view);
      const many = view.questions.length;
      if (many > 1) {
        setText(this.all, String(many));
        this.all.setAttribute("aria-label", `${ctx.word("heading/waiting")} ${many}`);
      }
      only(this.top, [this.shown.node, ...(many > 1 ? [this.all] : [])]);
      this.row = { node: this.top, news: view.questions.filter((q) => q.new).map((q) => q.question) };
      if (this.fresh(view) > 0) this.watch.observe(this.top);
    }
    only(this.node, [...told, ...(this.row ? [this.top] : [])]);
  }
}
