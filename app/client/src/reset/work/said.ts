// The top of the opening's work page: the last scene's line, or what finished jobs said, whichever came last. It keeps a room of its own
// whatever it says, so that no card moves when a line comes. The scene's line was read out on the scene's own screen, so it stands
// outside the part that is read out here.
import { el } from "../../ui/dom";
import { saidNodes } from "../party/ended";
import { lineNode } from "../scene/saying";
import type { ScreenContext, View } from "../shell/screen";

/** Drawn only when it says something else, so that a job's words are read out once. */
export function saidList(ctx: ScreenContext): { node: HTMLElement; draw(view: View | null): void } {
  const node = el("div", "work-said");
  const jobs = el("div"), scene = el("div");
  jobs.setAttribute("role", "status");
  node.append(jobs, scene);
  let saying = "";
  return {
    node,
    draw: (view) => {
      node.hidden = view === null;
      const line = view?.top_line ?? null, ended = !view || line ? [] : view.ended.filter((e) => !e.replaced);
      const now = view ? JSON.stringify([line, ended]) : "";
      if (now === saying) return;
      saying = now;
      jobs.replaceChildren(...(view ? saidNodes(ctx, { ...view, ended }) : []));
      scene.replaceChildren(...(line ? [lineNode(ctx, line, false)] : []));
      node.tabIndex = line || jobs.childElementCount > 0 ? 0 : -1;   // so the keys can scroll it
      node.scrollTop = 0;
    },
  };
}
