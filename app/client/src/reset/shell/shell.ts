// Puts the screen that the view calls for in the page, and leaves it alone while the player isn't finished with it.
import { noteScreen } from "../../telemetry";
import { layerOpen } from "../../ui/back";
import { DeviceSheet } from "../foot/device/sheet";
import { FeedbackSheet } from "../foot/feedback";
import type { AccountServer } from "../foot/device/account";
import { Head } from "../head/head";
import { TOWN } from "../places/page";
import { Visits } from "../places/visits";
import { Lightings } from "../scene/lightings";
import { Asking } from "../questions/asking";
import { Sight } from "../talk/sight";
import { Notes } from "../talk/notes";
import type { Actions } from "./actions";
import { AsItWas } from "./asitwas";
import type { Art } from "./art";
import type { Server } from "./server";
import { Last } from "../work/last";
import { Opened } from "./fresh";
import { Press } from "../work/press";
import { roomHolds } from "../work/said";
import { storyNow } from "./clock";
import { held as keyboard, toTitle } from "./focus";
import type { Held, Sent } from "./held";
import { cameBack } from "../renew";
import { keepReading } from "./parts";
import type { Screen, ScreenContext, ScreenRow, View, Where } from "./screen";
import { screens } from "./screens";
import { Trail } from "./trail";
import { wordIn } from "./words";

const onATab = (to: Where): to is Where & { readonly page: "card" | "skill" } => to.page === "card" || to.page === "skill";

export class Shell {
  private readonly asking: Asking;
  private readonly rows: readonly ScreenRow[];
  private readonly ctx: ScreenContext;
  private readonly head: Head;
  private up: { key: string; row: ScreenRow; screen: Screen } | null = null;
  /** The one in the page: `up`'s, or a place opened over it. */
  private mounted: Screen | null = null;
  private readonly visits: Visits;
  /** Screens with a place open over them, so that what was open and where they were is there again. */
  private readonly under = new Map<string, Screen>();
  /** The view on screen: older than the held one while a screen is holding. */
  private shown: View | null = null;
  /** How far down the player was on each screen that isn't in the page. */
  private readonly scrolls = new WeakMap<Screen, number>();
  /** The same by row, for a screen that is made again. */
  private readonly places = new Map<string, number>();
  private shownAt = 0;
  /** Where the keyboard was on each screen that isn't in the page, by the row's key, or by the screen for one over a row. */
  private readonly hands = new Map<string | Screen, (now: HTMLElement) => boolean>();
  private mountedAt: string | Screen = "";
  /** Up while the server works through the time away. The screen that was up is hidden under it, and what is unsaved on it stays. */
  private asItWas: AsItWas | null = null;
  /** Where the player asked to go, while a scene is still in front of it. */
  private going: Where | null = null;

  constructor(private readonly root: HTMLElement, private readonly held: Held, actions: Actions, private readonly art: Art,
    send: Server["feedback"], account: AccountServer, pages: readonly ScreenRow[] = [], clock: () => number = () => performance.now()) {
    const asking = this.asking = new Asking(() => this.ctx.done());
    this.rows = screens(asking, (view, ends) => this.ctx.fits(view, ends), pages);
    const press = new Press(clock);
    this.ctx = {
      feedback: new FeedbackSheet(send, (id) => this.ctx.word(id)),
      device: new DeviceSheet(account, (id, blanks) => this.ctx.word(id, blanks)),
      actions, art, asking, fresh: new Opened(actions), lightings: new Lightings(clock), last: new Last(), sight: new Sight(), visited: cameBack(), trail: new Trail(), notes: new Notes(press), press,
      word: (id, blanks) => {
        if (!this.shown) throw new Error("no view is on screen");
        return wordIn(this.shown, id, blanks);
      },
      now: () => (this.shown ? storyNow(this.shown, performance.now() - this.shownAt) : 0),
      fits: (view, ends) => roomHolds(this.root, this.ctx, view, ends),
      done: () => { if (this.held.latest) this.changed(this.held.latest); },
      turned: () => { this.head.drawNotes(); },
      goTo: (to) => {
        if (!this.shown || this.up?.screen.holding?.()) return;
        this.going = to;
        if (to.page === "store" || to.page === "skill") this.ctx.notes.used(this.ctx, this.shown, to.page, to.id);
        if (onATab(to)) { this.leave(to.page); this.visits.clear(); asking.closeAll(); }
        if (onATab(to) || this.up?.row.goalOnly) this.ctx.done();
        else this.arrive();
      },
    };
    this.visits = new Visits(this.ctx, () => this.ctx.done());
    this.head = new Head(this.ctx);
    held.onChange((sent) => this.changed(sent));
    actions.done = (action) => { if (this.shown) this.ctx.notes.did(this.ctx, this.shown, action); };
    root.addEventListener("click", (e) => { if (this.shown) this.ctx.notes.tapped(this.ctx, this.shown, e.target as Element); }, true);
  }

  get visited(): ScreenContext["visited"] {
    return this.ctx.visited;
  }

  /** A reload now would cut something: a scene or an end being read, something the player opened, or a press. */
  get busy(): boolean {
    return this.up?.row.goalOnly === true || layerOpen() || document.querySelector("dialog[open]") !== null
      || this.ctx.press.wait(this.ctx.press.now()) > 0;
  }

  private changed(sent: Sent): void {
    if (this.up?.screen.holding?.()) return;
    if (sent.kind === "view") this.show(sent.view);
    else this.showTownAsItWas(sent);
  }

  /** Goes on to where the player asked to go, if no scene is in front of it. A card and a skill are on the home screen's tabs. */
  private arrive(): void {
    const { going, up } = this;
    if (!going || !up || up.row.goalOnly || (onATab(going) && !up.screen.goTo)) return;
    this.going = null;
    if (going.page === "store") this.head.toStore(going.id);
    else if (going.page !== "card" && going.page !== "skill") this.visits.open({ page: going.page, id: going.id }, this.over(up.row));
    else up.screen.goTo!(going);
  }

  /** A card is on the work page and a skill on the town's: whatever else is up is left, and Back comes to it again, as far down
   * (SC2). A skill's row is further down its page, so Back is offered from that page too. */
  private leave(to: "card" | "skill"): void {
    const { up, asking, visits } = this;
    const { tab, day } = this.ctx.visited;
    const over = visits.all, questions = asking.ids, listed = asking.listed;
    if (!up || (to === "card" && tab === "work" && day === null && over.length === 0 && questions.length === 0 && !listed)) return;
    const at = window.scrollY, hand = keyboard(this.root);
    // The home screen's own, under what is over it.
    const home = up.row.id !== "home" ? this.places.get("home") ?? 0 : this.mounted === up.screen ? at : this.scrolls.get(up.screen) ?? 0;
    this.ctx.trail.push(() => {
      this.ctx.visited.tab = tab;
      this.ctx.done();
      window.scrollTo(0, home);
      if (listed) asking.openList();
      for (const id of questions) asking.open(id);
      for (const v of over) visits.open(v.to, v.over);
      this.ctx.visited.day = day;
      this.ctx.done();
      window.scrollTo(0, at);
      if (hand && !hand(this.root) && this.mounted) toTitle(this.mounted.node);   // the goal's button is made again
    });
  }

  /** What a page opened now would be over. */
  private over(row: ScreenRow): string {
    return row.id === "question" ? this.asking.current! : row.id;
  }

  private show(view: View): void {
    const was = this.shown;
    if (this.shown !== view) this.shownAt = performance.now();
    this.shown = view;
    this.ctx.lightings.hear([view.picture, ...view.places.filter((p) => p.place !== TOWN).map((p) => p.picture)]);   // the town place's is view.picture (places/page.ts)
    this.uncover();
    const row = this.rows.find((r) => r.when(view));
    if (!row) throw new Error("no screen for this view");
    const over = row.goalOnly ? null : this.over(row);
    this.visits.keep((o) => o === "home" || (o === "waiting" && this.asking.listed) || this.asking.has(o));
    const up = this.stand(row, row.id === "question" ? `question/${over}` : row.id);
    const screen = this.visits.top(over) ?? up.screen;
    const key = screen === up.screen ? up.key : screen;
    const moved = this.mount(screen, key);
    const settle = keepReading(moved ? null : was, view, screen.node, this.head.goalBottom());
    if (moved) this.ctx.press.turned();
    this.head.draw(view, !row.goalOnly, row.id === "home" && screen === up.screen, screen.node);
    screen.draw(view);
    this.head.drawNotes();
    settle();
    noteScreen(screen.where?.() ?? up.key);
    if (moved) window.scrollTo(0, this.scrolls.get(screen) ?? 0);
    if (moved && !this.root.contains(document.activeElement)) {
      if (!this.hands.get(key)?.(screen.node) && moved === "from the keyboard") toTitle(screen.node);
    }
    if (!this.visits.any) this.letGo();
    this.arrive();
  }

  /** The screen of the row that is up, whether or not a page is over it. */
  private stand(row: ScreenRow, key: string): { key: string; row: ScreenRow; screen: Screen } {
    const last = this.up;
    if (last?.key === key) return last;
    if (last) {
      const at = this.mounted === last.screen ? window.scrollY : this.scrolls.get(last.screen) ?? 0;
      this.places.set(last.key, at);
      if (this.visits.any || this.waitsUnder(last, key)) this.under.set(last.key, last.screen);
      else last.screen.left?.();
    }
    let screen = this.under.get(key);
    if (!screen) {
      screen = row.make(this.ctx);
      this.scrolls.set(screen, (row.keepsPlace && this.places.get(key)) || 0);
    }
    this.up = { key, row, screen };
    return this.up;
  }

  /** Puts this one in the page. False: it was there. */
  private mount(screen: Screen, key: string | Screen): false | "moved" | "from the keyboard" {
    const was = this.mounted, wasAt = this.mountedAt;
    this.mountedAt = key;
    if (was === screen) return false;
    this.mounted = screen;
    if (!was) { this.root.replaceChildren(this.head.node, screen.node); return "moved"; }
    this.scrolls.set(was, window.scrollY);
    const at = keyboard(was.node);
    if (at) this.hands.set(wasAt, at);
    if (!(this.up?.key === "scene" && this.under.has("home"))) was.away?.();   // a scene in the opening isn't leaving (waitsUnder)
    was.node.replaceWith(screen.node);   // the head stays, and what is in focus or open in it
    return at ? "from the keyboard" : "moved";
  }

  /** In the opening a scene over the work page isn't leaving it: the cards stand where they stood when it has been read. */
  private waitsUnder(was: { key: string }, now: string): boolean {
    return this.shown?.opened !== null && was.key === "home" && now === "scene";
  }

  private letGo(): void {
    if (this.up?.key === "scene" && this.under.has("home")) return;
    for (const screen of this.under.values()) if (screen !== this.up?.screen) screen.left?.();
    this.under.clear();
  }

  private showTownAsItWas(sent: Exclude<Sent, { kind: "view" }>): void {
    if (!this.asItWas) {
      this.asItWas = new AsItWas(this.art, sent);
      if (this.mounted) this.scrolls.set(this.mounted, window.scrollY);
      this.hide(true);
      this.mounted?.away?.();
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
    this.hide(false);
    this.root.removeAttribute("aria-busy");
    if (this.mounted) window.scrollTo(0, this.scrolls.get(this.mounted) ?? 0);
  }

  private hide(hidden: boolean): void {
    this.head.node.hidden = hidden;
    if (this.mounted) this.mounted.node.hidden = hidden;
  }
}
