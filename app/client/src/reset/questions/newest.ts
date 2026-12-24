// What stands over the cards on Tasks: what the last answer took, which is told on the tab it was given from, and the newest question, whose end has the count of all that wait and
// opens the list of them (SC16). It comes and goes only with no finger near, as the cards under it do (shell/press.ts).
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { givenNode } from "./given";
import { questionRow } from "./waiting";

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

  /** `again` draws the page once more; `counted`: a new question has been seen. */
  constructor(private readonly ctx: ScreenContext, private readonly again: () => void, counted: () => void) {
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
    const told = (ctx.asking.from ?? "work") === tab ? givenNode(ctx) : [];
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
    const rows = told;
    if (up && newest) {
      const top = el("div", "newest-question");
      top.append(questionRow(ctx, newest, view));
      if (view.questions.length > 1) top.append(this.all(view.questions.length));
      rows.push(top);
      this.row = { node: top, news: view.questions.filter((q) => q.new).map((q) => q.question) };
      if (this.fresh(view) > 0) this.watch.observe(top);
    }
    this.node.replaceChildren(...rows);
  }

  private all(n: number): HTMLElement {
    const all = el("button", "all-waiting", String(n));
    all.type = "button";
    all.setAttribute("aria-label", `${this.ctx.word("heading/waiting")} ${n}`);
    all.addEventListener("click", () => this.ctx.asking.openList());
    return all;
  }
}
