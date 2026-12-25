// The notes nobody has dismissed (SC53). There is one queue for the whole page and never more than one note up, in a small box laid
// over the page beside its thing, which has the ring. A note whose thing isn't in sight doesn't hold back one whose thing is. A note
// goes with its cross, or when its thing is used: every tap and every done action comes here.
// Where no gap holds it, on a phone none beside its thing, it lies over the strip (591): only from the first press after the strip's newest line has been on screen.
// A sheet is modal and over everything, so no note is up while one is.
import { httpApi } from "../../api/api";
import type { Wire } from "../../api/reset";
import { NEW_ACCOUNT } from "../../game/account/keeps";
import { el } from "../../ui/dom";
import { keptOf } from "../book/kept";
import { phone, wide } from "../frame/scroll";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import type { Press } from "../work/press";
import { cross } from "./cross";
import { linked } from "./leads";
import { Passed } from "./passed";
import { type Box, over, placeBy, type Spot } from "./place";
import { boxOf, clip, inSight, newestOn, rectOf, seenScreen, sheetUp, shownWhole, stripNode } from "./room";
import { thingOf } from "./things";

type Note = Wire["Note"];
type Beside = NonNullable<Note["beside"]>["to"];
type Used = Exclude<Beside, "question">;

/** What a tap opens, by where on the page it lands. The first that fits is the one. */
const TAPPED: readonly (readonly [string, Used, (n: HTMLElement) => string])[] = [
  ['.tab[data-tab="rules"]', "part", () => "rules"],
  ['[data-part="settings"]', "part", () => "settings"],
  [".store-row", "store", (n) => n.dataset["store"]!],
  [".skill-row", "skill", (n) => n.dataset["skill"]!],
  ["[data-card]", "card", (n) => n.dataset["card"]!],
];

const TAPPABLE = ".strip, button, a[href], input, select, textarea, summary, label, [role=\"button\"], [role=\"tab\"], [data-card]";
/** The widths the box is tried at, the widest first: a narrower one fits a narrower gap. */
const WIDTHS = [320, 240, 180];
/** A scroll has come to rest when none has come for this long. */
const REST_MS = 150;

export class Notes {
  /** Dismissed on this page. The server may not have heard yet. */
  private readonly gone = new Set<string>();
  /** Those a screen reader has been told. */
  private readonly told = new Set<string>();
  private readonly box = el("div", "note");
  private readonly say = el("div", "heard-only note-said");
  private readonly passed = new Passed();
  private up: { line: string; thing: HTMLElement } | null = null;
  private latest: { ctx: ScreenContext; view: View } | null = null;
  /** The note beside the settings (SC79), once it has been shown: the account is then past it, and no later view has it. */
  private mention: Note | null = null;
  private since: number | null = null;
  private timer = 0;
  private frame = 0;
  private rest = 0;
  /** What the box was last put down by, and where both stood. */
  private stood: { by: HTMLElement; from: Box; spot: Spot } | null = null;
  /** The strip's newest line that has been on screen, and the one a press has come after since. */
  private seen: Element | null = null;
  private pressed: Element | null = null;
  /** One is to lie over the strip as soon as it may. */
  private waits = false;
  /** The strip the box lies over, and the words as they were before they were cut to it. */
  private under: HTMLElement | null = null;
  private full: Node[] = [];
  private open: () => void = () => undefined;

  constructor(private readonly press: Press) {
    this.say.setAttribute("aria-live", "polite");
    this.box.hidden = true;
    document.body.append(this.box, this.say, this.passed.node);
    const again = (): void => { window.setTimeout(() => this.draw(), 0); };
    document.addEventListener("scroll", () => this.scroll(), true);
    document.addEventListener("click", () => {
      const line = newestOn(stripNode());
      if (line === this.seen) this.pressed = line;
    }, true);
    this.box.addEventListener("click", (e) => {
      if (this.box.classList.contains("cut") && !(e.target as Element).closest(".cross")) this.open();
    });
    this.box.addEventListener("keydown", (e) => {
      if (!this.box.classList.contains("cut") || !(e.target as Element).matches(".note-words") || (e.key !== "Enter" && e.key !== " ")) return;
      e.preventDefault();
      this.open();
    });
    document.addEventListener("close", again, true);
    document.addEventListener("click", again);
    window.addEventListener("resize", again);
  }

  /** Once a frame the box goes as far as what it stands by; a gap is looked for again at rest, or when it would cover something. */
  private scroll(): void {
    window.clearTimeout(this.rest);
    this.rest = window.setTimeout(() => this.draw(), REST_MS);
    this.frame ||= window.requestAnimationFrame(() => { this.frame = 0; this.follow(); });
  }

  private follow(): void {
    if (!this.up || !this.stood || this.box.hidden) return;
    const { by, from, spot } = this.stood, at = rectOf(by);
    const box = { left: spot.left + at.left - from.left, top: spot.top + at.top - from.top, width: this.box.offsetWidth, height: this.box.offsetHeight };
    const screen = seenScreen();
    const inside = box.left >= screen.left && box.top >= screen.top && box.left + box.width <= screen.left + screen.width
      && box.top + box.height <= screen.top + screen.height;
    if (!inside || !inSight(this.up.thing, screen) || this.taken(this.under).some((t) => over(box, t))) return this.draw();
    this.put(box);
  }

  /** The page has been drawn. */
  show(ctx: ScreenContext, view: View): void {
    this.latest = { ctx, view };
    this.draw();
  }

  /** Whether this press may bring a line of talk: the strip is in sight, its newest line had been, and no note is on it or waits for it. */
  leaves(strip: HTMLElement): boolean {
    return !sheetUp() && !this.waits && !this.under && shownWhole(strip) && this.pressed === newestOn(strip);
  }

  /** Puts up the note whose turn it is and places it by its thing, or takes the box away. */
  private draw(): void {
    if (!this.latest) return;
    const { ctx, view } = this.latest;
    this.waits = false;
    if (sheetUp()) return this.clear();
    const waiting = this.all(view).filter((n) => !this.gone.has(n.line));
    const found = (n: Note): { n: Note; thing: HTMLElement } | null => {
      const thing = thingOf(view, n);
      return thing ? { n, thing } : null;
    };
    const held = waiting.find((n) => n.line === this.up?.line);
    let next = held ? found(held) : null;
    for (let i = 0; !next && i < waiting.length; i++) next = found(waiting[i]!);
    if (!next) { this.clear(); this.look(); return; }
    // a new one doesn't come up under the finger that has just dismissed the last
    if (next.n.line !== this.up?.line) {
      this.since ??= this.press.now();
      const wait = this.press.wait(this.since);
      if (wait > 0) {
        this.waits = true;
        this.clear();
        this.look();
        window.clearTimeout(this.timer);
        this.timer = window.setTimeout(() => this.draw(), wait);
        return;
      }
      this.fill(ctx, view, next.n);
    }
    this.since = null;
    this.ring(view, next.n, next.thing);
    this.up = { line: next.n.line, thing: next.thing };
    if (this.place(next.thing)) {
      if (!this.told.has(next.n.line)) this.say.textContent = next.n.text;
      this.told.add(next.n.line);
      this.mentioned(next.n);
    } else this.box.hidden = true;   // its thing has the ring while it waits
    this.look();
  }

  private all(view: View): readonly Note[] {
    const kept = this.mention;
    return kept && !view.notes.some((n) => n.line === kept.line) ? [...view.notes, kept] : view.notes;
  }

  /** One that doesn't arrive leaves the account to be sent the note again. */
  private mentioned(n: Note): void {
    if (this.mention || n.beside?.to !== "part" || n.beside.id !== "settings") return;
    this.mention = n;
    httpApi.putMePresentation({ ...NEW_ACCOUNT, reminder_mentioned: true }).catch(() => undefined);
  }

  /** The strip's newest line counts as seen while the strip is on screen with nothing of ours over it. */
  private look(): void {
    const strip = stripNode();
    if (strip && !this.under && shownWhole(strip) && (this.box.hidden || !over(rectOf(strip), boxOf(this.box)))) this.seen = newestOn(strip);
  }

  private clear(): void {
    this.lie(null);
    this.box.hidden = true;
    this.up?.thing.classList.remove("noted");
  }

  private ring(view: View, n: Note, thing: HTMLElement): void {
    if (this.up && this.up.thing !== thing) this.up.thing.classList.remove("noted");
    thing.classList.toggle("noted", n.beside !== null && !thing.matches(".home-notes") && view.questions.length === 0);
  }

  private fill(ctx: ScreenContext, view: View, n: Note): void {
    const words = el("p", "note-words");
    words.append(...linked(ctx, view, n.text, n.links));
    this.box.dataset["note"] = n.line;
    this.lie(null);
    this.full = [...words.childNodes];
    this.box.replaceChildren(words, cross(ctx, () => this.dismiss(ctx, n.line)));
    this.open = () => {
      keptOf(ctx.actions).part = "notes";
      ctx.visited.tab = "book";
      this.dismiss(ctx, n.line);
      ctx.done();
    };
  }

  /** The cross. The keyboard, which was on it, goes to the thing. */
  private dismiss(ctx: ScreenContext, line: string): void {
    const thing = this.up?.thing;
    this.gone.add(line);
    ctx.actions.look({ note_ids: [line] }).catch(() => undefined);   // one that doesn't arrive is up again the next time
    this.draw();
    const button = thing?.matches("button") ? thing : thing?.querySelector<HTMLElement>("button");
    button?.focus({ preventScroll: true });
  }

  /** What can be tapped, as far as it is in sight. `but`: the strip, when the box is to lie over it. */
  private taken(but: HTMLElement | null = null): Box[] {
    const panel = wide() ? document.querySelector<HTMLElement>(".game > .panel") : null;
    return Array.from(document.querySelectorAll<HTMLElement>(TAPPABLE))
      .filter((n) => !this.box.contains(n) && !but?.contains(n))
      .map((n) => (panel?.contains(n) ? clip(rectOf(n), rectOf(panel)) : rectOf(n))).filter((r) => r.width > 0 && r.height > 0);
  }

  private put({ left, top }: Spot): void {
    this.box.style.left = `${left}px`;
    this.box.style.top = `${top}px`;
  }

  /** By its thing where a gap holds it, else over the strip, whose tap has another way; false where neither may. */
  private place(thing: HTMLElement): boolean {
    const keyboard = document.activeElement?.matches(".note-words") === true;   // taking the button away drops it
    this.lie(null);
    const screen = seenScreen(), taken = this.taken(), at = rectOf(thing), strip = stripNode();
    const beside = phone() && strip !== null && shownWhole(strip);
    this.box.hidden = false;
    for (const width of WIDTHS) {
      this.box.style.width = `${Math.min(width, screen.width)}px`;
      const spot = placeBy(at, { width: this.box.offsetWidth, height: this.box.offsetHeight }, screen, taken, beside);
      if (!spot) continue;
      this.put(spot);
      this.stood = { by: thing, from: boxOf(thing), spot };
      return true;
    }
    if (!strip || !shownWhole(strip)) return false;
    const room = boxOf(strip);
    if (this.taken(strip).some((t) => over(room, t))) return false;
    this.waits = this.pressed !== newestOn(strip);
    if (this.waits) return false;
    this.lie(strip);
    this.put(room);
    this.box.style.width = `${room.width}px`;
    this.box.style.height = `${room.height}px`;
    this.stood = { by: strip, from: room, spot: room };
    this.cut();
    if (keyboard) this.box.querySelector<HTMLElement>(".note-words")!.focus({ preventScroll: true });
    return true;
  }

  /** Takes the strip, or gives it back. While the box lies there the strip's own tap is off. */
  private lie(strip: HTMLElement | null): void {
    if (this.under) {
      this.under.inert = false;
      if (!strip) this.passed.tell(this.under);
    }
    this.under = strip;
    if (strip) {
      strip.inert = true;
      this.passed.cover(strip);
    }
    this.box.classList.toggle("over-strip", strip !== null);
    if (strip) return;
    this.box.style.height = "";
    if (this.box.classList.contains("cut")) {
      const words = this.box.querySelector(".note-words")!;
      words.replaceChildren(...this.full);
      words.removeAttribute("role");
      words.removeAttribute("tabindex");
    }
    this.box.classList.remove("cut");
  }

  /** Words too long for the strip's rows end at a whole word, and a tap then opens all of them. */
  private cut(): void {
    const words = this.box.querySelector<HTMLElement>(".note-words")!;
    const long = (): boolean => words.scrollHeight > words.clientHeight + 1;
    if (!long()) return;
    this.box.classList.add("cut");
    words.setAttribute("role", "button");
    words.setAttribute("tabindex", "0");
    const rest = words.textContent!.split(" ");
    do {
      rest.pop();
      words.textContent = `${rest.join(" ")}\u2026`;
    } while (rest.length > 1 && long());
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
    if (action.kind === "save_mix") this.used(ctx, view, "part", "mix");
  }

  /** This thing has been used: its note counts as dismissed. */
  used(ctx: ScreenContext, view: View, to: Used, id: string): void {
    const lines = this.all(view).filter((n) => !this.gone.has(n.line) && n.beside?.to === to && n.beside.id === id).map((n) => n.line);
    if (lines.length === 0) return;
    for (const line of lines) this.gone.add(line);
    ctx.actions.look({ note_ids: lines }).catch(() => undefined);
    window.setTimeout(() => ctx.done(), this.press.wait(this.press.now()));
  }
}
