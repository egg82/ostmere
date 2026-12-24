// This visit's talk, on the home screen under the newest question (SC48, SC49): each line with its speaker's face, a tap going to
// where they are. The view says what is said, and a nag, a raid and a reply to an answer look like the rest.
import type { Wire } from "../../api/reset";
import { el, tapFeedback } from "../../ui/dom";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { leads, whereIs } from "./leads";

type Line = Wire["Line"];

export class Talk {
  readonly node = el("ul", "talk");
  private drawn = "";
  /** The lines the server has been told were on screen: until it is, a reply comes again after a reload. */
  private readonly told = new Set<string>();
  private lines: readonly string[] = [];

  constructor(private readonly ctx: ScreenContext) {
    document.addEventListener("visibilitychange", () => { this.tell(); });
  }

  draw(view: View): void {
    // a line that has gone can come again, and is then to be reported again
    for (const l of this.told) if (!view.talk.some((t) => t.line === l)) this.told.delete(l);
    this.lines = view.talk.map((l) => l.line);
    this.tell();
    this.node.hidden = view.talk.length === 0;
    const now = JSON.stringify(view.talk.map((l) => [l, this.go(view, l) !== null]));
    if (now === this.drawn) return;   // what the player is reading, or has in focus, stays as it is
    this.drawn = now;
    this.node.replaceChildren(...view.talk.map((l) => this.row(view, l)));
  }

  private tell(): void {
    const news = this.lines.filter((l) => !this.told.has(l));
    if (news.length === 0 || !this.node.isConnected || document.visibilityState === "hidden") return;
    for (const l of news) this.told.add(l);
    this.ctx.actions.look({ talk_ids: news }).catch(() => { for (const l of news) this.told.delete(l); });
  }

  /** To who speaks, or to the one thing that a line with no speaker names. */
  private go(view: View, l: Line): (() => void) | null {
    if (l.person === null) return l.links.length === 1 ? leads(this.ctx, view, l.links[0]!) : null;
    const to = whereIs(view, l.person);
    return to && (() => { this.ctx.goTo(to); });
  }

  private row(view: View, l: Line): HTMLElement {
    const go = this.go(view, l);
    const node = el(go ? "button" : "div", `talk-line ${l.voice}`);
    if (go) {
      node.setAttribute("type", "button");
      node.addEventListener("click", () => { tapFeedback(); go(); });
    }
    if (l.voice === "person") {
      const name = l.name ?? "";
      node.append(face(this.ctx.art, l.person ?? "", l.face, name), el("span", "talk-name", name), " ");
    }
    node.append(el("span", "talk-words", l.text));
    const row = el("li");
    row.append(node);
    return row;
  }
}
