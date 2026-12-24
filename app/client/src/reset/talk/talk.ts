// This visit's talk (SC48, SC49), said in the strip under the picture: a line at a press, once the strip's newest line has been on screen,
// and none that would push out this visit's story. A note that waits for the strip goes first (notes.ts). In one column that has no
// strip it is plain lines at the end of Tasks. The view says what is said, and a nag, a raid and a reply look like the rest.
import { el } from "../../ui/dom";
import { phone, wide } from "../frame/scroll";
import type { Strip } from "../frame/strip";
import { lineNode } from "../scene/saying";
import type { ScreenContext, View } from "../shell/screen";

export class Talk {
  /** The plain lines. */
  readonly node = el("div", "talk-end");
  private drawn = "";
  private view: View | null = null;
  /** Said in the strip and still owed as far as the server has answered, and whether it has stood there in sight. */
  private readonly said = new Map<string, boolean>();

  constructor(private readonly ctx: ScreenContext, private readonly strip: Strip) {
    this.node.hidden = true;
    // after what the press did, and after the notes have had their turn at it
    document.addEventListener("click", () => { window.setTimeout(() => { this.next(); }, 0); });
  }

  draw(view: View): void {
    this.view = view;
    for (const [id, seen] of this.said) {
      if (!view.talk.some((l) => l.line === id && l.unheard) || (!seen && !this.strip.has(id))) this.said.delete(id);
    }
    const plain = !wide() && !phone() && view.opened === null;
    this.node.hidden = !plain || view.talk.length === 0;
    if (plain) this.under(view);
    else this.report(view);
  }

  private under(view: View): void {
    const now = JSON.stringify(view.talk.map((l) => ({ ...l, unheard: null })));
    if (now !== this.drawn) {   // what the player is reading stays as it is
      this.drawn = now;
      this.node.replaceChildren(...view.talk.map((l) => lineNode(this.ctx, l, false)));
    }
    this.ctx.sight.watch("talk", this.ctx.actions, new Map(view.talk.map((l, i) => [this.node.children[i]!, [l]])));
  }

  private next(): void {
    const { view, ctx, strip } = this;
    if (!view || view.scene || ctx.asking.current !== null || document.visibilityState === "hidden" || !ctx.notes.leaves(strip.node)) return;
    const line = view.talk.find((l) => l.unheard && !this.said.has(l.line) && strip.hasRoom(view, l));
    if (!line) return;
    strip.add(line);
    this.said.set(line.line, false);
    this.report(view);
    ctx.turned();
  }

  /** Tells the server of those that have stood in the strip in sight, again if that didn't arrive. */
  private report(view: View): void {
    const { sight, actions } = this.ctx, said = view.talk.filter((l) => this.said.has(l.line));
    sight.report(actions, said.filter((l) => this.said.get(l.line)));
    const standing = said.filter((l) => !this.said.get(l.line) && this.strip.has(l.line));
    sight.watch("talk", actions, new Map([[this.strip.node, standing]]), () => { for (const l of standing) this.said.set(l.line, true); });
  }
}
