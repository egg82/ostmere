// The strip under the picture (SC77): what finished jobs said, short scenes (SC5) and the last line of a longer one, the newest at the
// bottom, as many as fit whole. Its room is set by css/frame.css, and what it says never changes it.
import { el, setText } from "../../ui/dom";
import { hasBook, openToday } from "../book/today";
import { told } from "../party/ended";
import { shortScene } from "../scene/play";
import { lineNode } from "../scene/saying";
import type { ScreenContext, View } from "./screen";
import { wide } from "./scroll";

type Line = NonNullable<View["top_line"]>;

/** More than any strip has room for. */
const KEPT = 40;

export class Strip {
  readonly node = el("div", "strip");
  private readonly lines = el("div", "lines");
  /** The strip's own button, for a keyboard and a screen reader: a tap anywhere else in it does the same. */
  private readonly toBook = el("button", "said-open");
  private readonly said = new Set<string>();
  private view: View | null = null;
  /** Short scenes said here that the server isn't told of yet. */
  private owed: string[] = [];
  private open = false;

  constructor(private readonly ctx: ScreenContext) {
    this.lines.setAttribute("role", "log");
    this.toBook.type = "button";
    this.node.append(this.lines, this.toBook);
    this.node.addEventListener("click", (e) => {
      const own = (e.target as Element).closest("button");
      if (this.view && (own === null || own === this.toBook)) openToday(ctx, this.view);
    });
    document.addEventListener("visibilitychange", () => { this.report(); });
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => { this.trim(); }).observe(this.node);
  }

  /** Whether these lines fit in it together, whole. */
  holds(lines: readonly Line[]): boolean {
    const { hidden } = this.node, probe = el("div", "lines probe");
    this.node.hidden = false;
    probe.append(...lines.map((l) => lineNode(this.ctx, l, false)));
    this.node.append(probe);
    const fits = probe.scrollHeight <= this.lines.clientHeight + 1;
    probe.remove();
    this.node.hidden = hidden;
    return fits;
  }

  /** Says the scene that is next, if it is a short one. In one column every scene has the page. */
  take(view: View, past: Set<string>): void {
    const scene = wide() ? shortScene(view, past, (lines) => this.holds(lines)) : null;
    if (!scene) return;
    past.add(scene.key);
    this.owed.push(scene.sceneId!);
    for (const l of scene.lines) this.say(l.line, l);
  }

  /** `open`: it is on the page, and not under the Map or the Book. */
  draw(view: View, open: boolean): void {
    this.view = view;
    this.open = open;
    this.toBook.hidden = !hasBook(view);
    if (!this.toBook.hidden) setText(this.toBook, this.ctx.word("heading/happened"));
    const ends = told(view).filter((e) => !e.replaced && e.lines.length > 0);
    for (const e of ends) this.say(`${e.card} ${e.at}`, e.lines.at(-1)!);
    if (view.top_line) this.say(view.top_line.line, view.top_line);
    this.trim();
    const short = ends.filter((e) => e.unheard && e.lines.length === 1 && this.ctx.fits(view, [e]));
    this.ctx.sight.watch("room", this.ctx.actions, new Map([[this.node, this.node.hidden ? [] : short]]));
    this.report();
  }

  private say(key: string, line: Line): void {
    if (this.said.has(key)) return;
    this.said.add(key);
    this.lines.append(lineNode(this.ctx, line, false));
  }

  /** The oldest go until the rest fit. The newest stays. */
  private trim(): void {
    const { children, clientHeight: room } = this.lines;
    while (children.length > 1 && (children.length > KEPT || (room > 0 && this.lines.scrollHeight > room + 1))) children[0]!.remove();
  }

  private report(): void {
    if (!this.open || document.visibilityState === "hidden") return;
    for (const id of this.owed.splice(0)) void this.tell(id);
  }

  private async tell(id: string): Promise<void> {
    const refused = await this.ctx.actions.act({ kind: "scene_shown", scene_id: id }).catch(() => ({ why: "no answer" }));
    if (refused && refused.why !== "gone") this.owed.push(id);   // told with the next view
  }
}
