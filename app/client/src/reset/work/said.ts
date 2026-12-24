// The top of the opening's work page: the last scene's line, or what finished jobs said, whichever came last. It keeps a room of its own
// whatever it says, so that no card moves when a line comes. The scene's line was read out on the scene's own screen, so it stands
// outside the part that is read out here. Words that are more than the room holds were told as a scene first (scene/play.ts).
import { el, setText } from "../../ui/dom";
import { hasBook, openToday } from "../book/today";
import { saidNodes, told } from "../party/ended";
import { lineNode } from "../scene/saying";
import type { ScreenContext, View } from "../shell/screen";

/** Measured on a copy of the room, at the page's own width and text size. */
export function roomHolds(root: HTMLElement, ctx: ScreenContext, view: View, ends: View["ended"]): boolean {
  const probe = el("div", "home-screen room-probe"), room = el("div", "work-said");
  room.append(...saidNodes(ctx, { ...view, ended: [...ends] }));
  probe.append(room);
  root.append(probe);
  const over = room.scrollHeight > room.clientHeight + 1;
  probe.remove();
  return !over;
}

/** What the room says of the jobs: the newest, and those before it of one line each while all of it fits. A newest one that is more
 * than the room holds has been read, and its last line stands there. */
function jobNodes(ctx: ScreenContext, view: View): HTMLElement[] {
  const ends = told(view).filter((e) => !e.replaced);
  const newest = ends.pop();
  if (!newest) return [];
  const last = newest.lines.at(-1);
  if (last && (newest.lines.length > 1 || !ctx.fits(view, [newest]))) return [lineNode(ctx, last, false, { view, went: (go) => { go(); } })];
  const shown = [newest];
  for (let e = ends.pop(); e && e.lines.length <= 1 && ctx.fits(view, [e, ...shown]); e = ends.pop()) shown.unshift(e);
  return saidNodes(ctx, { ...view, ended: shown });
}

/** Drawn only when it says something else, so that a job's words are read out once. */
export function saidList(ctx: ScreenContext): { node: HTMLElement; draw(view: View | null): void } {
  const node = el("div", "work-said");
  const jobs = el("div"), scene = el("div");
  jobs.setAttribute("role", "status");
  // the room's own button, for a keyboard and a screen reader: a tap anywhere else in the room does the same
  const toBook = el("button", "said-open");
  toBook.type = "button";
  node.append(jobs, scene, toBook);
  let on: View | null = null;
  node.addEventListener("click", (e) => {
    const own = (e.target as Element).closest("button");
    if (on && (own === null || own === toBook)) openToday(ctx, on);
  });
  let saying = "";
  const reported = new Set<string>();

  /** A job's one short line has had its turn once the room is on screen, whether it is in it or newer words have its place. A longer
   * one is reported by the screen that told it. */
  const report = (view: View): void => {
    if (!node.isConnected || document.visibilityState === "hidden") return;
    const owed = view.ended.filter((e) => e.unheard && e.lines.length === 1 && !reported.has(`${e.card} ${e.at}`) && ctx.fits(view, [e]));
    if (owed.length === 0) return;
    const keys = owed.map((e) => `${e.card} ${e.at}`);
    for (const k of keys) reported.add(k);
    ctx.actions.look({ talk_ids: owed.map((e) => e.lines[0]!.line) }).catch(() => { for (const k of keys) reported.delete(k); });
  };

  return {
    node,
    draw: (view) => {
      on = view;
      node.hidden = view === null;
      toBook.hidden = view === null || !hasBook(view);
      if (!toBook.hidden) setText(toBook, ctx.word("heading/happened"));
      const line = view?.top_line ?? null;
      const now = view ? JSON.stringify([line, line ? [] : view.ended.filter((e) => !e.replaced).map((e) => ({ ...e, unheard: null }))]) : "";
      if (now !== saying) {
        saying = now;
        jobs.replaceChildren(...(view && !line ? jobNodes(ctx, view) : []));
        scene.replaceChildren(...(line ? [lineNode(ctx, line, false)] : []));
      }
      if (view && !node.hidden) report(view);
    },
  };
}
