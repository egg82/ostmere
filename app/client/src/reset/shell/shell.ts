// Puts the screen that the view calls for in the page, and leaves it alone while the player isn't finished with it.
import { el, setText } from "../../ui/dom";
import { Head } from "../head/head";
import { Asking } from "../questions/asking";
import { Pictured } from "../scene/picture";
import type { Actions } from "./actions";
import type { Art } from "./art";
import { Opened } from "./fresh";
import { storyNow } from "./clock";
import type { Held, Sent } from "./held";
import type { Screen, ScreenContext, ScreenRow, View } from "./screen";
import { screens } from "./screens";
import { wordIn } from "./words";

export class Shell {
  private readonly rows: readonly ScreenRow[];
  private readonly ctx: ScreenContext;
  private readonly head: Head;
  private up: { id: string; screen: Screen } | null = null;
  /** The view on screen: older than the held one while a screen is holding. */
  private shown: View | null = null;
  /** How far down each screen the player was when it went. */
  private readonly places = new Map<string, number>();
  private shownAt = 0;

  constructor(private readonly root: HTMLElement, private readonly held: Held, actions: Actions, private readonly art: Art,
    pages: readonly ScreenRow[] = []) {
    const asking = new Asking(() => this.ctx.done());
    this.rows = screens(asking, pages);
    this.ctx = {
      actions, art, asking, fresh: new Opened(actions), visited: { place: null },
      word: (id, blanks) => {
        if (!this.shown) throw new Error("no view is on screen");
        return wordIn(this.shown, id, blanks);
      },
      now: () => (this.shown ? storyNow(this.shown, performance.now() - this.shownAt) : 0),
      done: () => { if (this.held.view) this.show(this.held.view); },
      goTo: (to) => {
        if (!this.shown || this.up?.screen.holding?.()) return;
        if (asking.asked(this.shown)) asking.close();
        if (asking.listed) asking.closeList();
        this.up?.screen.goTo?.(to);
      },
    };
    this.head = new Head(this.ctx);
    held.onChange((sent) => this.changed(sent));
  }

  private changed(sent: Sent): void {
    if (this.up?.screen.holding?.()) return;
    if (sent.kind === "view") this.show(sent.view);
    else this.showTownAsItWas(sent);
  }

  private show(view: View): void {
    if (this.shown !== view) this.shownAt = performance.now();
    this.shown = view;
    this.root.removeAttribute("aria-busy");
    const row = this.rows.find((r) => r.when(view));
    if (!row) throw new Error("no screen for this view");
    const fresh = this.up?.id !== row.id;
    if (fresh) {
      if (this.up) this.places.set(this.up.id, window.scrollY);
      const last = this.up?.screen;
      last?.left?.();
      this.up = { id: row.id, screen: row.make(this.ctx) };
      if (last) last.node.replaceWith(this.up.screen.node);   // the head stays, and what is in focus or open in it
      else this.root.replaceChildren(this.head.node, this.up.screen.node);
    }
    this.head.draw(view, !row.goalOnly);
    this.up!.screen.draw(view);
    if (fresh) window.scrollTo(0, (row.keepsPlace && this.places.get(row.id)) || 0);
  }

  private showTownAsItWas(sent: Exclude<Sent, { kind: "view" }>): void {
    if (this.root.getAttribute("aria-busy")) return;   // the same picture is up already
    this.up = null;
    const node = el("main", "town-screen as-it-was");
    const name = el("h1", "screen-title");
    const picture = new Pictured(this.art);
    setText(name, sent.town);
    picture.draw(sent.picture, null);
    node.append(picture.node, name);
    this.root.replaceChildren(node);
    this.root.setAttribute("aria-busy", "true");
  }
}
