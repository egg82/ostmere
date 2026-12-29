// The notes nobody has dismissed (SC53). There is one queue for the whole page and never more than one note up, in a small box laid
// over the page beside its thing, which glows, and it goes where its thing goes. A thing past the screen's edge is pointed to from
// there, and one on another tab from that tab's mark; neither holds back a note whose thing is in sight. A note goes with its cross,
// or when its thing is used: every tap and every done action comes here.
// It comes in only with no finger down and none just lifted (work/press.ts). A scene and a sheet have the page to themselves. One that
// has no room waits, its thing unlit, and the next behind it while its thing is in sight (925); after a whole visit of that
// (waited.ts) it may lie over things to tap. By a tab's mark there is room only right by the mark, over nothing to read or press.
import type { Wire } from "../../api/reset";
import { bringIntoView, el } from "../../ui/dom";
import { wide } from "../frame/scroll";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import type { Press } from "../work/press";
import { cross } from "./cross";
import { cut, keepKeys, uncut, wordsOf } from "./fit";
import { leads, linked, way } from "./leads";
import { Mention } from "./mention";
import { type Box, edgeOf, may, meets, over, placeBy, pointAt, type Round, type Side, type Spot } from "./place";
import { covered, readable, rectOf, seenFor, seenScreen } from "./room";
import { type Found, TAPPED, thingOf, type Used } from "./things";
import { Waited } from "./waited";
import { opens } from "../sound/press";

type Note = Wire["Note"];

type Due = Found & { readonly n: Note };

const TAPPABLE = "button, a[href], input, select, textarea, summary, label, [role=\"button\"], [role=\"tab\"], [data-card]";
/** What a note lies on only once it has waited a visit is every button that can be pressed, but for the face of a tile that only opens what it has to say. */
const PRESSED = "button, [role=\"button\"], [role=\"tab\"]";
const pressed = (n: HTMLElement): boolean => !(n as HTMLButtonElement).disabled && n.getAttribute("aria-disabled") !== "true"
  && !(n.classList.contains("card-tap") && ["unready", "goal"].some((c) => n.parentElement!.classList.contains(c)));
/** The strip, the tabs, the bars over the tabs, the goal line and the mix bar at the head (919), and the step for a stopped mix
 *  wherever it stands (SC43), and an opened need (SC83). */
const NEVER = ".strip, .tabs, .trail-bar, .th-foot, .stop-lesson, .goal-bar, .th-split, .need-panel";
const HEADINGS = "h2, h3, h4";
/** The widths the box is tried at, the widest first. */
const WIDTHS = [320, 240, 180];
/** How far the box keeps from the screen's edges. */
const MARGIN = 8;
/** A scroll has come to rest when none has come for this long. */
const REST_MS = 150;
const RANK: Readonly<Record<Found["at"], number>> = { here: 0, above: 1, below: 1, tab: 2 };
const EDGE: Readonly<Partial<Record<Found["at"], readonly Side[]>>> = { above: ["under"], below: ["over"] };

export class Notes {
  /** Dismissed on this page. The server may not have heard yet. */
  private readonly gone = new Set<string>();
  /** Those a screen reader has been told. */
  private readonly told = new Set<string>();
  private readonly box = el("div", "note");
  private readonly say = el("div", "heard-only note-said");
  private readonly mention = new Mention();
  private readonly waited = new Waited();
  private up: Due | null = null;
  /** The lines of the notes that found no room. */
  private readonly held = new Set<string>();
  private latest: { ctx: ScreenContext; view: View } | null = null;
  private since: number | null = null;
  private timer = 0;
  private frame = 0;
  private rest = 0;
  /** Where the box was last put, and where what it stands by was. */
  private stood: { due: Due; from: Box; spot: Spot } | null = null;

  constructor(private readonly press: Press) {
    this.say.setAttribute("aria-live", "polite");
    this.box.hidden = true;
    document.body.append(this.box, this.say);
    const again = (): void => { window.setTimeout(() => this.draw(), 0); };
    // a scroll inside the note is none of the page's
    document.addEventListener("scroll", (e) => { if (!this.box.contains(e.target as Node)) this.scroll(); }, true);
    this.box.addEventListener("click", (e) => { if (!(e.target as Element).closest("button")) this.toThing(); });
    this.box.addEventListener("keydown", keepKeys);
    this.box.addEventListener("keydown", (e) => {
      if (!(e.target as Element).matches('.note-words[role="button"]') || (e.key !== "Enter" && e.key !== " ")) return;
      e.preventDefault();
      this.toThing();
    });
    document.addEventListener("close", again, true);
    document.addEventListener("click", again);
    window.addEventListener("resize", again);
    // its words can take their size after it is placed, with no event of the page: a face that loads, a new text size
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(again).observe(this.box);
  }

  /** Once a frame the box goes as far as its thing; what has come in sight is looked for at rest. */
  private scroll(): void {
    window.clearTimeout(this.rest);
    this.rest = window.setTimeout(() => this.draw(), REST_MS);
    this.frame ||= window.requestAnimationFrame(() => { this.frame = 0; this.follow(); });
  }

  private follow(): void {
    if (!this.up || !this.latest || this.box.hidden) return;
    const now = thingOf(this.latest.view, this.up.n);
    if (now?.thing !== this.up.thing || now.at !== this.up.at || !this.place(this.up, true)) this.draw();
  }

  private toThing(): void {
    if (this.up && EDGE[this.up.at]) bringIntoView(document, this.up.thing);
  }

  /** The page has been drawn. */
  show(ctx: ScreenContext, view: View): void {
    this.latest = { ctx, view };
    this.draw();
  }

  /** Puts up the note whose turn it is and places it, or takes the box away. One that finds no place holds the next back while its
   *  thing is in sight (925): out of sight it lets them go first, and is first again when it is back. */
  private draw(): void {
    if (!this.latest) return;
    const { ctx, view } = this.latest;
    window.clearTimeout(this.timer);
    if (document.visibilityState !== "hidden") this.waited.here();
    if (covered()) return this.clear();
    const rank = (d: Due): number => (d.n.line === this.up?.n.line && d.at !== "tab" ? -1 : RANK[d.at]);
    const found = this.mention.among(view).filter((n) => !this.gone.has(n.line))
      .flatMap((n): Due[] => { const at = thingOf(view, n); return at ? [{ ...at, n }] : []; });
    const back = found.find((d) => d.at === "here" && this.held.has(d.n.line));
    const shown = this.box.hidden ? null : this.up;
    for (const due of back ? [back] : found.sort((a, b) => rank(a) - rank(b))) {
      if (this.fits(ctx, view, due)) return this.come(ctx, view, due, shown);
      if (due.at === "tab") this.waited.waits(due.n.line);
      if (due.at !== "here") continue;
      this.held.add(due.n.line);
      this.waited.waits(due.n.line);
      break;
    }
    this.since = null;
    this.clear();
  }

  /** One that would come in where none stood, another note or the same by its thing after its tab, waits for the finger to be up. */
  private come(ctx: ScreenContext, view: View, due: Due, shown: Due | null): void {
    const { n } = due;
    if (shown?.n.line !== n.line || (shown.at === "tab") !== (due.at === "tab")) {
      this.since ??= this.press.now();
      const wait = this.press.wait(this.since);
      if (wait > 0) {
        this.clear();
        this.timer = window.setTimeout(() => this.draw(), wait);
        return;
      }
    }
    this.since = null;
    this.held.delete(n.line);
    this.waited.found(n.line);
    this.light(view, due);
    const words = wordsOf(this.box);
    const button = EDGE[due.at] !== undefined && !words.querySelector(".way");
    if (button) words.setAttribute("role", "button"); else words.removeAttribute("role");
    opens(words);
    if (button || this.box.classList.contains("long")) words.setAttribute("tabindex", "0"); else words.removeAttribute("tabindex");
    if (!this.told.has(n.line)) this.say.textContent = n.text;
    this.told.add(n.line);
    this.mention.shown(n);
  }

  /** False: no side of what it stands by has room. */
  private fits(ctx: ScreenContext, view: View, due: Due): boolean {
    if (due.n.line !== this.box.dataset["note"]) this.fill(ctx, view, due.n);
    this.box.hidden = false;
    const fits = this.place(due);
    this.box.hidden = !fits;
    return fits;
  }

  private clear(): void {
    this.box.hidden = true;
    this.up?.thing.classList.remove("noted");
  }

  private light(view: View, due: Due): void {
    if (this.up?.thing !== due.thing) this.up?.thing.classList.remove("noted");
    this.up = due;
    due.thing.classList.toggle("noted", due.n.beside !== null && !due.thing.matches(".home-notes") && view.questions.length === 0);
  }

  private fill(ctx: ScreenContext, view: View, n: Note): void {
    const words = el("p", "note-words"), go = n.leads && leads(ctx, view, n.leads);
    words.append(...(go ? [way(go, n.text, (g) => { this.dismiss(ctx, n.line); g(); })] : linked(ctx, view, n.text, n.links)));
    this.box.dataset["note"] = n.line;
    this.box.replaceChildren(words, cross(ctx, () => this.dismiss(ctx, n.line)));
    this.box.classList.remove("long");
  }

  /** The cross. The keyboard, which was on it, goes to the thing. */
  private dismiss(ctx: ScreenContext, line: string): void {
    const thing = this.up?.thing;
    this.gone.add(line);
    this.waited.forget(line);
    ctx.actions.look({ note_ids: [line] }).catch(() => undefined);   // one that doesn't arrive is up again the next time
    this.draw();
    const button = thing?.matches("button") ? thing : thing?.querySelector<HTMLElement>("button");
    button?.focus({ preventScroll: true });
  }

  private round(): Round {
    const all = (selector: string): HTMLElement[] => Array.from(document.querySelectorAll<HTMLElement>(selector)).filter((n) => !this.box.contains(n));
    const boxes = (nodes: HTMLElement[]): Box[] => nodes.map(rectOf).filter((r) => r.width > 0 && r.height > 0);
    const { left, top, width, height } = seenScreen();
    return { screen: { left: left + MARGIN, top: top + MARGIN, width: width - 2 * MARGIN, height: height - 2 * MARGIN }, never: boxes(all(NEVER)), ready: boxes(all(PRESSED).filter(pressed)), headings: boxes(all(HEADINGS)), taps: boxes(all(TAPPABLE).filter((n) => !n.parentElement?.closest(TAPPABLE))) };
  }

  private put(spot: Spot, by: Box, points: boolean): void {
    this.box.style.left = `${spot.left}px`;
    this.box.style.top = `${spot.top}px`;
    this.box.dataset["side"] = points && meets(spot, this.size(), by) ? spot.side : "";
    this.box.style.setProperty("--point", `${pointAt(spot, this.size(), by)}px`);
  }

  private size(): { width: number; height: number } {
    return { width: this.box.offsetWidth, height: this.box.offsetHeight };
  }

  /** A note about nothing stands at the foot of a wide page's strip, over the store's line, where the room under the strip's last
   *  line holds it whole. The box of a tapped person lies in that room too (places/looking.ts). */
  private atFoot({ screen, taps }: Round): boolean {
    const strip = document.querySelector<HTMLElement>(".left > .strip"), lines = strip?.querySelector<HTMLElement>(":scope > .lines");
    if (!strip || !lines) return false;
    const room = rectOf(lines), last = lines.lastElementChild;
    const under = [document.querySelector<HTMLElement>(".scene-box .who-card:not([hidden])"), strip.querySelector<HTMLElement>(":scope > .stop-lesson")];
    this.box.style.width = `${Math.min(WIDTHS[0]!, room.width)}px`;
    uncut(this.box);
    const spot: Spot = { left: room.left, top: rectOf(strip).top + rectOf(strip).height - this.size().height - MARGIN, side: "over" };
    const box = { ...spot, ...this.size() };
    if (spot.top < (last ? rectOf(last).top + rectOf(last).height : room.top) + MARGIN || spot.top + box.height > screen.top + screen.height
      || [...taps, ...under.flatMap((n) => (n ? [rectOf(n)] : []))].some((t) => over(box, t))) return false;
    this.put(spot, box, false);
    this.box.classList.add("at-foot");
    this.stood = null;
    return true;
  }

  /** It stays on the side it is on for as long as it may, and is else placed afresh. At rest it also leaves a tile that has become ready under it. */
  private place(due: Due, scrolling = false): boolean {
    const { thing, at } = due, round = this.round(), rect = rectOf(thing), points = !thing.matches(".home-notes");
    this.box.classList.remove("at-foot");
    if (!points && wide() && this.atFoot(round)) return true;
    const by = at === "above" || at === "below" ? edgeOf(rect, seenFor(thing, round.screen), at) : rect;
    const was = this.stood;
    // at rest, what is under a note by a tab is looked at afresh
    if (was && was.due.n.line === due.n.line && was.due.at === at && (at !== "tab" || scrolling)) {
      const spot = { ...was.spot, left: was.spot.left + by.left - was.from.left, top: was.spot.top + by.top - was.from.top };
      const box = { ...spot, ...this.size() };
      if (may(box, by, round) && (scrolling || !round.ready?.some((r) => !over(r, by) && over(box, r)))) { this.put(spot, by, points); return true; }
    }
    const words = wordsOf(this.box), read = words.scrollTop;
    const among: Round = at === "tab" ? { ...round, read: readable().filter((n) => !this.box.contains(n)).map(rectOf) } : round;
    const size = (width: number): void => {
      this.box.style.width = `${Math.min(width, round.screen.width)}px`;
      cut(this.box, by, round);
    };
    let best: { spot: Spot; cost: number; width: number } | null = null;
    for (const width of WIDTHS) {
      size(width);
      const found = placeBy(by, this.size(), among, EDGE[at], this.waited.through(due.n.line));
      if (found && (!best || found.cost < best.cost)) best = { ...found, width };
    }
    if (!best) { this.stood = null; return false; }
    size(best.width);
    words.scrollTop = read;
    this.put(best.spot, by, points);
    this.stood = { due, from: { left: by.left, top: by.top, width: by.width, height: by.height }, spot: best.spot };
    return true;
  }

  /** A tap on the page. One on a note itself uses nothing. */
  tapped(ctx: ScreenContext, view: View, on: Element): void {
    if (on.closest(".note")) return;
    for (const [where, to, id] of TAPPED) {
      const hit = on.closest<HTMLElement>(where);
      if (hit) return this.used(ctx, view, to, id(hit));
    }
  }

  /** The server has done this. */
  did(ctx: ScreenContext, view: View, action: Action): void {
    if (action.kind === "save_mix" || action.kind === "save_own") this.used(ctx, view, "part", "mix");
  }

  /** This thing has been used: its note counts as dismissed. */
  used(ctx: ScreenContext, view: View, to: Used, id: string): void {
    const lines = this.mention.among(view).filter((n) => !this.gone.has(n.line) && n.beside?.to === to && n.beside.id === id).map((n) => n.line);
    if (lines.length === 0) return;
    for (const line of lines) {
      this.gone.add(line);
      this.waited.forget(line);
    }
    ctx.actions.look({ note_ids: lines }).catch(() => undefined);
    window.setTimeout(() => ctx.done(), this.press.wait(this.press.now()));
  }
}
