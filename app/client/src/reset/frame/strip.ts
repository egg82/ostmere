// The strip under the picture (SC77): what finished jobs said, short scenes (SC5) and the last line of a longer one, the newest at the
// bottom, as many as fit whole. Its room is set by css/frame.css, and what it says never changes it.
import { el, setText } from "../../ui/dom";
import { hasBook, openToday } from "../book/today";
import { told } from "../party/ended";
import { shortScene } from "../scene/play";
import { lineNode } from "../scene/saying";
import type { ScreenContext, View } from "../shell/screen";
import { phone, wide } from "./scroll";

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
  /** The room its lines have, as it last was on screen. Null: it hasn't been. */
  private room: { wide: number; high: number } | null = null;

  /** `page`: where a copy is measured, as this may be off the page or hidden. */
  constructor(private readonly ctx: ScreenContext, private readonly page: HTMLElement) {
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
    this.measure();
    if (!this.room) return true;
    const probe = el("div", "strip probe");
    probe.style.width = `${this.room.wide}px`;
    probe.append(...lines.map((l) => lineNode(this.ctx, l, false)));
    this.page.append(probe);
    const fits = probe.scrollHeight <= this.room.high + 1;
    probe.remove();
    return fits;
  }

  private measure(): void {
    const { clientWidth: wide, clientHeight: high } = this.lines;
    if (high > 0) this.room = { wide, high };
  }

  /** Says the scene that is next, if it is a short one of the picture that is up. In one column that isn't a phone's every scene has the page. */
  take(view: View, past: Set<string>, drawing: string | null): void {
    const scene = wide() || phone() ? shortScene(view, past, drawing, (lines) => this.holds(lines)) : null;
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
    for (const e of ends) this.say(`${e.card} ${e.at}`, e.lines.at(-1)!, e.lines.length > 1);
    if (view.top_line) this.say(view.top_line.line, view.top_line, true);
    this.trim();
    const short = view.ended.filter((e) => e.unheard && e.lines.length === 1 && this.ctx.fits(view, [e]));
    this.ctx.sight.watch("room", this.ctx.actions, new Map([[this.node, this.node.hidden ? [] : short]]));
    this.report();
  }

  /** `heard`: a scene's own screen read it out, so it isn't read out again here. */
  private say(key: string, line: Line, heard = false): void {
    if (this.said.has(key)) return;
    this.said.add(key);
    const node = lineNode(this.ctx, line, false);
    if (heard) node.setAttribute("aria-live", "off");
    this.lines.append(node);
  }

  /** The oldest go until the rest fit. The newest stays. */
  private trim(): void {
    this.measure();
    const { lines } = this, room = lines.clientHeight;
    while (lines.childElementCount > 1 && (lines.childElementCount > KEPT || (room > 0 && lines.scrollHeight > room + 1))) lines.firstElementChild!.remove();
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
