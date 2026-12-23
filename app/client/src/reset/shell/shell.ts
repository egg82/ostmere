// Puts the screen that the view calls for in the page, and leaves it alone while the player isn't finished with it.
import { Head } from "../head/head";
import { Asking } from "../questions/asking";
import { Notes } from "../talk/notes";
import type { Actions } from "./actions";
import { AsItWas } from "./asitwas";
import type { Art } from "./art";
import { Opened } from "./fresh";
import { storyNow } from "./clock";
import type { Held, Sent } from "./held";
import type { Screen, ScreenContext, ScreenRow, View, Where } from "./screen";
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
  /** Up while the server works through the time away. The screen that was up is hidden under it, and what is unsaved on it stays. */
  private asItWas: AsItWas | null = null;
  /** Where the player asked to go, while a scene is still in front of it. */
  private going: Where | null = null;

  constructor(private readonly root: HTMLElement, private readonly held: Held, actions: Actions, private readonly art: Art,
    pages: readonly ScreenRow[] = []) {
    const asking = new Asking(() => this.ctx.done());
    this.rows = screens(asking, pages);
    this.ctx = {
      actions, art, asking, fresh: new Opened(actions), visited: { place: null }, notes: new Notes(),
      word: (id, blanks) => {
        if (!this.shown) throw new Error("no view is on screen");
        return wordIn(this.shown, id, blanks);
      },
      now: () => (this.shown ? storyNow(this.shown, performance.now() - this.shownAt) : 0),
      done: () => { if (this.held.latest) this.changed(this.held.latest); },
      goTo: (to) => {
        if (!this.shown || this.up?.screen.holding?.()) return;
        if (asking.asked(this.shown)) asking.close();
        if (asking.listed) asking.closeList();
        this.going = to;
        if (this.up?.screen.goTo) this.arrive();
        else this.ctx.done();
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

  /** Goes on to where the player asked to go, if the town is up. */
  private arrive(): void {
    const { going, up } = this;
    if (!going || !up?.screen.goTo) return;
    this.going = null;
    if (going.page === "store") this.head.toStore(going.id);
    else up.screen.goTo(going);
  }

  private show(view: View): void {
    if (this.shown !== view) this.shownAt = performance.now();
    this.shown = view;
    this.uncover();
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
    this.head.draw(view, !row.goalOnly, row.id === "home");
    this.up!.screen.draw(view);
    if (fresh) window.scrollTo(0, (row.keepsPlace && this.places.get(row.id)) || 0);
    this.arrive();
  }

  private showTownAsItWas(sent: Exclude<Sent, { kind: "view" }>): void {
    if (!this.asItWas) {
      this.asItWas = new AsItWas(this.art, sent);
      if (this.up) this.places.set(this.up.id, window.scrollY);
      this.under(true);
      this.root.prepend(this.asItWas.node);
      this.root.setAttribute("aria-busy", "true");
      window.scrollTo(0, 0);
    }
    this.asItWas.draw(sent);
  }

  private uncover(): void {
    if (!this.asItWas) return;
    this.asItWas.end();
    this.asItWas = null;
    this.under(false);
    this.root.removeAttribute("aria-busy");
    if (this.up) window.scrollTo(0, this.places.get(this.up.id) ?? 0);
  }

  private under(hidden: boolean): void {
    this.head.node.hidden = hidden;
    if (this.up) this.up.screen.node.hidden = hidden;
  }
}
