// The strip under the picture (SC77): what finished jobs said, short scenes (SC5) and the last line of a longer one, the newest at the
// bottom, as many as fit whole, and between them replies and this visit's talk (talk/talk.ts). Its room is set by css/frame.css, and what it says never changes it.
import { el } from "../../ui/dom";
import { told } from "../party/ended";
import { endKey, owedBy, playOf, shortScene, wordsOf, type Play } from "../scene/play";
import { lineNode } from "../scene/saying";
import { cues } from "../sound/cues";
import type { ScreenContext, View } from "../shell/screen";
import { phone, wide } from "./scroll";

type Line = NonNullable<View["top_line"]>;

/** More than any strip has room for. */
const KEPT = 40;
/** How long a line stands before talk may push it out (ruling 612). */
const READ_MS = 4000;

/** The first step for a stopped mix (SC43), or "" once it has been dealt with. */
export function stopStep(ctx: ScreenContext, view: View): string {
  const mix = view.mixes.find((m) => m.mix === view.stop_lesson);
  return mix?.retired ? ctx.word("stopped_edit", { card: mix.retired.name, new: mix.retired.heir.name, mix: mix.name }) : "";
}

export class Strip {
  readonly node = el("div", "strip");
  private readonly lines = el("div", "lines");
  /** The first step for a stopped mix (SC43). */
  private readonly step = el("p", "stop-lesson");
  private readonly said = new Set<string>();
  /** What stands here, since when it has been on screen (null: it isn't), and whether it was before, here or on a screen of its own. */
  private readonly from = new Map<Element, { line: Line; at: number | null; stood: boolean }>();
  /** What was on screen for the first time with the last view. */
  private fresh: readonly Line[] = [];
  private view: View | null = null;
  /** What the player has gone past elsewhere: the scenes, and the jobs whose words had one (shell.ts). */
  private past: ReadonlySet<string> = new Set();
  /** The jobs whose words have stood here in sight. */
  private readonly stood = new Set<string>();
  /** Short scenes said here that the server isn't told of yet. */
  private owed: string[] = [];
  /** Those it is being told of now. */
  private readonly asking = new Set<string>();
  private open = false;
  private loaded = false;
  /** The room its lines have, as it last was on screen. Null: it hasn't been. */
  private room: { wide: number; high: number } | null = null;
  private readonly sizes: ResizeObserver | null = null;

  /** `page`: where a copy is measured, as this may be off the page or hidden. */
  constructor(private readonly ctx: ScreenContext, private readonly page: HTMLElement) {
    this.lines.setAttribute("role", "log");
    this.node.append(this.lines, this.step);
    document.addEventListener("visibilitychange", () => { this.stamp(); this.report(); });
    if (typeof ResizeObserver !== "undefined") this.sizes = new ResizeObserver(() => { this.trim(); });
    this.sizes?.observe(this.node);
  }

  /** Whether these lines fit in it together, whole. */
  holds(lines: readonly Line[]): boolean {
    this.measure();
    return !this.room || this.heightOf(lines, this.room.wide) <= this.room.high + 1;
  }

  private heightOf(lines: readonly Line[], wide: number): number {
    const probe = el("div", "strip probe");
    probe.style.width = `${wide}px`;
    probe.append(...lines.map((l) => lineNode(this.ctx, l, false)));
    this.page.append(probe);
    const high = probe.scrollHeight;
    probe.remove();
    return high;
  }

  hasStood(end: View["ended"][number]): boolean {
    return this.stood.has(endKey(end));
  }

  /** Whether what these jobs said will be read here: it fits whole with what comes after it, and the strip is one that is on the page. */
  fits(view: View, ends: readonly View["ended"][number][]): boolean {
    const top = view.top_line, lines = ends.filter((e) => !this.stood.has(endKey(e))).flatMap((e) => wordsOf(view, e));
    if (lines.length === 0) return true;
    if (view.opened !== null) return this.holds(lines);
    if (!wide() && !phone()) return false;
    return this.holds(top && !this.said.has(top.line) && !lines.some((l) => l.line === top.line) ? [...lines, top] : lines);
  }

  private measure(): void {
    const { clientWidth: wide, clientHeight: high } = this.lines;
    if (high > 0 && !this.node.classList.contains("tall")) this.room = { wide, high };
  }

  /** The scene that is next, if it is one to say here: a short one of the picture that is up. In one column that isn't a phone's every scene has the page. */
  short(view: View, past: ReadonlySet<string>, drawing: string | null): Play | null {
    if (!wide() && !phone()) return null;
    const owed = owedBy(view, past);
    return shortScene(view, past, drawing, (lines) => this.holds([...lines, ...owed.flatMap((e) => wordsOf(view, e)).filter((l) => !lines.includes(l))]));
  }

  /** Says that scene. */
  take(view: View, past: Set<string>, drawing: string | null): void {
    this.past = past;
    const owed = owedBy(view, past);
    const scene = this.short(view, past, drawing);
    if (!scene) return;
    this.sayEnds(view, owed);   // they came before it, and after it they would push it out
    past.add(scene.key);
    this.owed.push(scene.sceneId!);
    for (const l of scene.lines) this.say(l.line, l);
  }

  /** `open`: it is on the page, and not under the Map or the Book. */
  draw(view: View, open: boolean): void {
    this.putAway(view);
    this.view = view;
    this.open = open;
    const owed = view.opened === null ? owedBy(view, this.past) : [];
    if (!this.loaded) for (const l of view.stood) this.say(l.line, l, true);   // said before this load
    this.loaded = true;
    this.sayEnds(view, owed);
    if (view.top_line) this.say(view.top_line.line, view.top_line, true);
    this.step.textContent = this.page.querySelector(".mix-page") ? "" : stopStep(this.ctx, view);
    this.step.hidden = this.step.textContent === "";
    this.trim();
    this.stamp();
    const short = view.opened === null ? owed : view.ended.filter((e) => e.unheard && e.lines.length === 1 && this.ctx.fits(view, [e]));
    this.ctx.sight.watch("room", this.ctx.actions, new Map([[this.node, this.node.hidden ? [] : short]]));
    if (open && document.visibilityState !== "hidden" && short.length > 0 && !this.covered(view)) for (const e of short) this.stood.add(endKey(e));
    this.report();
  }

  /** What the server let stand and doesn't any more goes (1042). */
  private putAway(view: View): void {
    const gone = new Set((this.view?.stood ?? []).map((l) => l.line).filter((line) => !view.stood.some((l) => l.line === line)));
    for (const [node, { line }] of this.from) {
      if (!gone.has(line.line)) continue;
      this.from.delete(node);
      node.remove();
    }
  }

  /** A screen of its own is up in its place, or about to be. */
  private covered(view: View): boolean {
    return playOf(view, this.past, (ends) => this.fits(view, ends), (e) => this.hasStood(e)) !== null;
  }

  /** The last line of each job, or all of one that is `owed`, which had no scene. */
  private sayEnds(view: View, owed: View["ended"]): void {
    for (const e of told(view).filter((e) => (!e.replaced || (e.unheard && view.opened === null)) && e.lines.length > 0)) {
      const lines = wordsOf(view, e);
      if (owed.includes(e)) lines.slice(0, -1).forEach((l, i) => { this.say(`${e.card} ${e.at} ${i}`, l); });
      this.say(`${e.card} ${e.at}`, lines.at(-1)!, lines.length > 1 && !owed.includes(e));
    }
  }

  /** `heard`: a scene's own screen read it out, so it isn't read out again here. */
  private say(key: string, line: Line, heard = false): void {
    if (this.said.has(key)) return;
    this.said.add(key);
    this.put(line, heard);
  }

  private put(line: Line, heard: boolean): void {
    const node = lineNode(this.ctx, line, false);
    if (heard) node.setAttribute("aria-live", "off");
    this.from.set(node, { line, at: null, stood: heard });
    this.lines.append(node);
  }

  /** Whether this line is in it still. */
  has(line: string): boolean {
    return Array.from(this.lines.children).some((n) => this.from.get(n)?.line.line === line);
  }

  /** Whether these can be said at once: they push out nothing that came with the same view. */
  takes(lines: readonly Line[]): boolean {
    return this.fresh.length + lines.length === 1 || this.holds([...this.fresh, ...lines]);
  }

  /** It is on screen, under no screen of its own. */
  standing(): boolean {
    return this.open && !this.node.hidden && document.visibilityState !== "hidden" && this.view !== null && !this.covered(this.view);
  }

  /** Its newest line has been on screen long enough to be read, and with it all the others. */
  read(): boolean {
    const newest = this.lines.lastElementChild, at = newest ? this.from.get(newest)!.at : 0;
    return at !== null && (newest === null || performance.now() - at >= READ_MS);
  }

  /** Says a line of talk or a reply. */
  add(line: Line): void {
    this.put(line, false);
    this.trim();
    this.stamp();
  }

  private stamp(): void {
    if (!this.standing()) return this.covers();
    const here = [...this.from.values()], now = performance.now();
    this.fresh = here.filter((h) => !h.stood).map((h) => h.line);
    const shown = this.fresh.map((l) => l.line);
    cues().open(this.view!.sounds, shown);
    cues().show(shown);
    for (const h of here) {
      h.at ??= now;
      h.stood = true;
    }
  }

  /** It is out of sight, and what stands in it isn't being read. */
  covers(): void {
    for (const h of this.from.values()) h.at = null;
  }

  /** Above text size 1, and for a line with amounts under it, a strip of one column is as tall as its newest line needs, so that it is never cut (SC77). */
  private grow(): void {
    this.node.style.height = "";
    this.node.classList.remove("tall");
    this.measure();
    const newest = this.lines.lastElementChild;
    if (!newest) return;
    this.sizes?.observe(newest);   // a change of the text's size reaches it, where the strip's own height is held
    if (!(this.lines.clientHeight > 0) || wide() || !(Number(document.documentElement.style.getPropertyValue("--ts")) > 1 || newest.querySelector(".moved"))) return;
    const over = this.heightOf([this.from.get(newest)!.line], this.room!.wide) - this.room!.high;
    if (over <= 1) return;
    this.node.style.height = `${this.node.offsetHeight + over}px`;
    this.node.classList.add("tall");
  }

  /** The oldest go until the rest fit. The newest stays. */
  private trim(): void {
    this.grow();
    const { lines } = this, room = lines.clientHeight;
    while (lines.childElementCount > 1 && (lines.childElementCount > KEPT || (room > 0 && lines.scrollHeight > room + 1))) {
      this.from.delete(lines.firstElementChild!);
      lines.firstElementChild!.remove();
    }
  }

  /** Whether this view shows the town as it was before a scene said here, and the server is being told of that scene, or is as the page is drawn. */
  waits({ scene }: View): boolean {
    return scene !== null && (this.asking.has(scene.scene_id) || (this.owed.includes(scene.scene_id) && this.reports()));
  }

  private reports(): boolean {
    return this.open && document.visibilityState !== "hidden";
  }

  private report(): void {
    if (this.reports()) for (const id of this.owed.splice(0)) void this.tell(id);
  }

  private async tell(id: string): Promise<void> {
    this.asking.add(id);
    const before = this.view ? owedBy(this.view, this.past).filter((e) => this.hasStood(e)) : [];
    if (before.length > 0) this.ctx.sight.report(this.ctx.actions, before);   // the record has them in the order they came
    const refused = await this.ctx.actions.act({ kind: "scene_shown", scene_id: id }).catch(() => ({ why: "no answer" }));
    this.asking.delete(id);
    if (!refused) return;
    this.ctx.done();   // no view has come that the page could be drawn from
    if (refused.why !== "gone") this.owed.push(id);   // told with the next view
  }
}
