// Puts the screen that the view calls for in the page, and leaves it alone while the player isn't finished with it.
import { noteScreen } from "../../telemetry";
import { keptOf } from "../book/kept";
import { layerOpen } from "../../ui/back";
import { More } from "../foot/more/more";
import type { AccountServer } from "../foot/device/account";
import { Head } from "../head/head";
import { onATab, showAnswer } from "../talk/leads";
import { TOWN } from "../places/town";
import { Visits } from "../places/visits";
import { Lightings } from "../scene/lightings";
import { Asking } from "../questions/asking";
import { Sight } from "../talk/sight";
import { Notes } from "../talk/notes";
import type { Actions } from "./actions";
import { Cover } from "./asitwas";
import type { Art } from "./art";
import type { Server } from "./server";
import { Last } from "../work/last";
import { shutSheet } from "../work/onesheet";
import { Opened } from "./fresh";
import { Press } from "../work/press";
import { Frame } from "../frame/frame";
import { homeScreen } from "./home";
import { storyNow } from "./clock";
import { held as keyboard, toTitle } from "./focus";
import type { Held, Sent } from "./held";
import { cameBack } from "../renew";
import { keepReading } from "./parts";
import type { Screen, ScreenContext, ScreenRow, View, Where } from "./screen";
import { scrolled, scrollPage, wide } from "../frame/scroll";
import { column, screens } from "./screens";
import { Trail } from "./trail";
import { wordIn } from "./words";

export class Shell {
  private readonly asking: Asking;
  private readonly rows: readonly ScreenRow[];
  private readonly ctx: ScreenContext;
  private readonly head: Head;
  private readonly frame: Frame;
  private readonly past = new Set<string>();   // the scenes the player has gone past
  private up: { key: string; row: ScreenRow; screen: Screen } | null = null;
  /** The one in the page: `up`'s, or a place opened over it. */
  private mounted: Screen | null = null;
  private readonly visits: Visits;
  /** Screens with a place or a question open over them, so that what was open and where they were is there again. */
  private readonly under = new Map<string, Screen>();
  /** The view on screen: older than the held one while a screen is holding. */
  private shown: View | null = null;
  /** How far down the player was on each screen that isn't in the page. */
  private readonly scrolls = new WeakMap<Screen, number>();
  /** The same by row, for a screen that is made again. */
  private readonly places = new Map<string, number>();
  private shownAt = 0;
  private real: View | null = null;   // the server's, that `shown` was made from
  /** The view that the page round a scene was last drawn from, and since when it had been on screen. */
  private stood: { view: View; at: number } | null = null;
  /** Where the keyboard was on each screen that isn't in the page, by the row's key, or by the screen for one over a row. */
  private readonly hands = new Map<string | Screen, (now: HTMLElement) => boolean>();
  /** The scene beside it. */
  private telling: Screen | null = null;
  private mountedAt: string | Screen = "";
  private readonly cover: Cover;
  /** Where the player asked to go, while a scene is still in front of it. */
  private going: Where | null = null;

  constructor(private readonly root: HTMLElement, private readonly held: Held, actions: Actions, art: Art,
    server: Pick<Server, "feedback" | "credits">, account: AccountServer, pages: readonly ScreenRow[] = [], clock: () => number = () => performance.now()) {
    const asking = this.asking = new Asking(() => this.ctx.done(), () => this.ctx.visited.tab);
    this.rows = screens(asking, { fits: (view, ends) => this.ctx.fits(view, ends), stood: (end) => this.ctx.stood(end) }, this.past, pages, (ctx) => homeScreen(ctx, this.frame));
    const press = new Press(clock);
    this.ctx = {
      more: new More((id, blanks) => this.ctx.word(id, blanks), server, account),
      actions, art, asking, fresh: new Opened(actions), lightings: new Lightings(clock), last: new Last(), sight: new Sight(), visited: cameBack(), trail: new Trail(), notes: new Notes(press), press,
      word: (id, blanks) => {
        if (!this.shown) throw new Error("no view is on screen");
        return wordIn(this.shown, id, blanks);
      },
      now: () => (this.shown ? storyNow(this.shown, performance.now() - this.shownAt) : 0),
      fits: (view, ends) => this.frame.strip.fits(view, ends),
      stood: (end) => this.frame.strip.hasStood(end),
      comes: (past) => (held.view ? column(held.view, this.frame.saidWith(held.view, past), this.ctx) : null),
      toTab: (tab) => { this.under.get("home")?.left?.(); this.under.delete("home"); this.visits.clear(); asking.closeAll(); this.ctx.visited.tab = tab; this.ctx.done(); },
      done: () => { if (this.held.latest) this.changed(this.held.latest); },
      turned: () => { if (this.shown) this.ctx.notes.show(this.ctx, this.shown); },
      goTo: (to) => {
        if (!this.shown || this.up?.screen.holding?.()) return;
        this.going = to; this.head.shut();
        if (to.page === "store" || to.page === "skill") this.ctx.notes.used(this.ctx, this.shown, to.page, to.id);
        if (onATab(to)) { this.leave(to); this.visits.clear(); asking.closeAll(); }
        if (onATab(to) || this.up?.row.goalOnly) this.ctx.done();
        else this.arrive();
      },
    };
    this.cover = new Cover(root, art, () => { this.goUnder(); }, () => { this.comeBack(); });
    this.visits = new Visits(this.ctx, () => this.ctx.done());
    this.frame = new Frame(this.ctx);
    root.replaceChildren(this.frame.node);
    this.head = new Head(this.ctx, this.frame);
    held.tellWhen = (tell) => { press.whenOver(tell); };
    held.onChange((sent) => this.changed(sent));
    actions.done = (action) => { if (this.shown) this.ctx.notes.did(this.ctx, this.shown, action); };
    root.addEventListener("click", (e) => { if (this.shown) this.ctx.notes.tapped(this.ctx, this.shown, e.target as Element); }, true);
  }

  get visited(): ScreenContext["visited"] { return this.ctx.visited; }

  /** A reload now would cut something: a scene or an end being read, something the player opened, or a press. */
  get busy(): boolean {
    return this.up?.row.goalOnly === true || layerOpen() || document.querySelector("dialog[open]") !== null
      || this.ctx.press.wait(this.ctx.press.now()) > 0;
  }

  private changed(sent: Sent): void {
    if (this.up?.screen.holding?.()) return;
    if (sent.kind === "view") this.show(sent.view);
    else if (this.cover.up || !this.shown) this.cover.draw(sent);
    else this.cover.wait(() => this.show(this.held.view!), () => (this.up?.screen.holding?.() ? null : this.held.latest));
  }

  /** Goes on to where the player asked to go, if no scene is in front of it. A card, a skill and a store are on the home screen's tabs. */
  private arrive(): void {
    const { going, up } = this;
    if (!going || !up || up.row.goalOnly || (onATab(going) && !up.screen.goTo)) return;
    this.going = null;
    if (!onATab(going) && (going.page === "place" || going.page === "road" || going.page === "rim")) this.visits.open({ page: going.page, id: going.id }, this.over(up.row));
    else up.screen.goTo!(going);
    if (going.answer) showAnswer(this.root, going.answer);
  }

  /** A card is on the work page, a store on its own, a skill and the town's page on the Town tab and a person's page in the Book: whatever else is up is left, and Back comes to it
   * again, as far down (SC2). A skill's row is further down its page, so Back is offered from that page too. A day has a Back of its own. */
  private leave(to: Where): void {
    const { up, asking, visits } = this;
    const { tab, day } = this.ctx.visited;
    const over = visits.all, questions = asking.ids, listed = asking.listed;
    const own = to.page === "card" || to.page === "next" ? "work" : to.page === "store" ? "stores" : to.page === "place" ? "town" : null;
    if (!up || ((to.page === "day" || own !== null && (tab ?? "work") === own) && day === null && over.length === 0 && questions.length === 0 && !listed)) return;
    const at = scrolled(), hand = keyboard(this.root), book = keptOf(this.ctx.actions).keep();
    // The home screen's own, under what is over it.
    const home = up.row.id !== "home" ? this.places.get("home") ?? 0 : this.mounted === up.screen ? at : this.scrolls.get(up.screen) ?? 0;
    this.ctx.trail.push(() => {
      book();
      this.ctx.visited.tab = tab;
      this.ctx.done();
      scrollPage(home);
      if (listed) asking.openList();
      for (const id of questions) asking.open(id);
      for (const v of over) visits.open(v.to, v.over, v.inner);
      this.ctx.visited.day = day;
      this.ctx.done();
      scrollPage(at);
      if (hand && !hand(this.root) && this.mounted) toTitle(this.mounted.node);   // the goal's button is made again
    });
  }

  /** What a page opened now would be over. */
  private over(row: ScreenRow): string {
    return row.id === "question" ? this.asking.current! : row.id;
  }

  /** What the page is drawn from. With a scene nobody has read the server sends the town as it was before it: when the strip tells of that
   * scene at once, the page stands as it is till the answer. */
  private drawnFrom(sent: View): { view: View; at: number } {
    const { stood } = this;
    const was = this.shown;
    this.shown ??= sent;   // the strip's words are a view's
    this.frame.say(sent, this.past);
    if (stood && this.frame.strip.waits(sent) && !this.rowOf(stood.view).goalOnly) return stood;
    return { view: sent, at: sent === was || this.real === this.held.told ? this.shownAt : performance.now() };
  }

  private rowOf(view: View): ScreenRow {
    const row = this.rows.find((r) => r.when(view));
    if (!row) throw new Error("no screen for this view");
    return row;
  }

  private show(sent: View): void {
    const was = this.shown, hand = keyboard(this.root);
    this.cover.off();
    const from = this.drawnFrom(sent), { view } = from;
    if (view === sent) this.real = this.held.told;
    [this.shown, this.shownAt] = [view, from.at];
    this.ctx.lightings.hear([view.picture, ...view.places.filter((p) => p.place !== TOWN).map((p) => p.picture)]);   // the town place's is view.picture (places/page.ts)
    const row = this.rowOf(view);
    if (!row.goalOnly || (wide() && !this.mounted)) this.stood = from;
    if (row.goalOnly && wide() && !this.mounted) this.standRound(view);
    const over = row.goalOnly ? null : this.over(row);
    this.visits.keep((o) => o === "home" || (o === "waiting" && this.asking.listed) || this.asking.has(o));
    const up = this.stand(row, row.id === "question" ? `question/${over}` : row.id);
    const screen = this.visits.top(over) ?? up.screen;
    const key = screen === up.screen ? up.key : screen;
    const moved = row.goalOnly ? this.tell(screen) : this.mount(screen, key);
    const settle = keepReading(moved ? null : was, view, screen.node, this.head.goalBottom());
    if (moved) this.ctx.press.turned();
    this.head.draw(view, !row.goalOnly, row.id === "home" && screen === up.screen, screen.node);
    screen.draw(view);
    if (row.id !== "home" || screen !== up.screen) this.frame.draw(view, false, screen.place);
    settle();
    noteScreen(screen.where?.() ?? up.key);
    if (moved && !(row.goalOnly && wide())) scrollPage(this.scrolls.get(screen) ?? 0);
    if (!this.root.contains(document.activeElement)) {
      if (!moved) hand?.(this.root);   // what had the keyboard was drawn away: what stands in its place has it (SC69)
      else if (!this.hands.get(key)?.(screen.node) && moved === "from the keyboard") toTitle(screen.node);
      if (moved === "from the keyboard" && typeof requestAnimationFrame !== "undefined") requestAnimationFrame(() => requestAnimationFrame(() => document.activeElement?.scrollIntoView({ block: "nearest" })));   // not under the foot (SC69), whose height is told a frame on
    }
    if (!this.visits.any && row.id !== "question") this.letGo();
    this.arrive();
    this.ctx.notes.show(this.ctx, view);
  }

  /** A wide page has the rest of itself round a scene, though it opens on one. */
  private standRound(view: View): void {
    const row = this.rows.find((r) => !r.goalOnly && r.when(view))!;
    const key = row.id === "question" ? `question/${this.over(row)}` : row.id;
    const { screen } = this.stand(row, key);
    this.mount(screen, key);
    screen.draw(view);
  }

  /** The screen of the row that is up, whether or not a page is over it. */
  private stand(row: ScreenRow, key: string): { key: string; row: ScreenRow; screen: Screen } {
    const last = this.up;
    if (last?.key === key) return last;
    if (last) {
      const at = this.mounted === last.screen ? scrolled() : this.scrolls.get(last.screen) ?? 0;
      this.places.set(last.key, at);
      if (this.visits.any || row.id === "question" || this.waitsUnder(last, key)) this.under.set(last.key, last.screen);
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

  /** A scene stands in the picture's column, beside the screen that is in the page. */
  private tell(screen: Screen): false | "moved" {
    if (this.frame.telling && this.telling === screen) return false;
    if (this.mounted && !this.frame.telling) this.leaveAsItIs(this.mounted, this.mountedAt);
    this.telling = screen;
    this.frame.tell(screen.node);
    return "moved";
  }

  /** What is in the page goes out of it or out of reach: how far down it was and where the keyboard was are kept. */
  private leaveAsItIs(was: Screen, at: string | Screen): boolean {
    shutSheet();   // first: the keyboard goes back to its tile
    this.scrolls.set(was, scrolled());
    const hand = keyboard(was.node);
    if (hand) this.hands.set(at, hand);
    if (!(this.up?.key === "scene" && this.under.has("home"))) was.away?.();   // a scene in the opening isn't leaving (waitsUnder)
    return hand !== null;
  }

  /** Puts this one in the page. False: it was there. */
  private mount(screen: Screen, key: string | Screen): false | "moved" | "from the keyboard" {
    const was = this.mounted, wasAt = this.mountedAt;
    this.mountedAt = key;
    const told = this.frame.telling, byHand = told && keyboard(this.telling!.node) !== null;
    if (told) this.frame.tell(null);
    if (was === screen) return told ? byHand ? "from the keyboard" : "moved" : false;
    this.mounted = screen;
    if (!was) { this.frame.mount(screen.node); return byHand ? "from the keyboard" : "moved"; }
    const hand = told ? byHand : this.leaveAsItIs(was, wasAt);
    this.frame.mount(screen.node);
    return hand ? "from the keyboard" : "moved";
  }

  /** In the opening a scene over the work page isn't leaving it: the cards stand where they stood when it has been read. On a wide
   * page no scene is leaving what stands beside it. */
  private waitsUnder(was: { key: string }, now: string): boolean {
    if (wide() && (now === "scene" || now === "end")) return true;
    return this.shown?.opened !== null && was.key === "home" && now === "scene";
  }

  private letGo(): void {
    if ((this.up?.key === "scene" && this.under.has("home")) || (wide() && this.up?.row.goalOnly)) return;
    for (const screen of this.under.values()) if (screen !== this.up?.screen) screen.left?.();
    this.under.clear();
  }

  /** The page goes under the town as it was: hidden, and what is unsaved on it stays. */
  private goUnder(): void {
    shutSheet();
    if (this.mounted) this.scrolls.set(this.mounted, scrolled());
    this.frame.node.hidden = true;
    this.mounted?.away?.();
  }

  private comeBack(): void {
    this.frame.node.hidden = false;
    if (this.mounted) scrollPage(this.scrolls.get(this.mounted) ?? 0);
  }
}
