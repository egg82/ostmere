// The notes nobody has dismissed (SC53). There is one queue for the whole page and never more than one note up, in a small box laid
// over the page beside its thing, which has the ring. A note whose thing isn't in sight doesn't hold back one whose thing is. A note
// goes with its cross, or when its thing is used: every tap and every done action comes here.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { canMake } from "../mixes/rules/rulenew";
import type { Action } from "../shell/actions";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import type { Press } from "../work/press";
import { linked } from "./leads";
import { type Box, placeBy } from "./place";

type Note = Wire["Note"];
type Beside = NonNullable<Note["beside"]>["to"];
type Used = Exclude<Beside, "question">;

/** What a tap opens, by where on the page it lands. The first that fits is the one. */
const TAPPED: readonly (readonly [string, Used, (n: HTMLElement) => string])[] = [
  [".mix-rules summary", "part", () => "rules"],
  [".store-row", "store", (n) => n.dataset["store"]!],
  [".skill-row", "skill", (n) => n.dataset["skill"]!],
  ["[data-card]", "card", (n) => n.dataset["card"]!],
];

/** Where each kind of thing is in the page. */
const THING: Readonly<Partial<Record<Beside, (id: string) => string>>> = {
  card: (id) => `[data-card="${id}"]`,
  store: (id) => `.store-row[data-store="${id}"], .head-tiles`,   // the tiles stand for the stores while those are folded away
  skill: (id) => `.skill-row[data-skill="${id}"]`,
  question: (id) => `[data-question="${id}"]`,
  part: (id) => ({ mix: ".to-day", rules: ".mix-rules", coming: ".coming-line" })[id] ?? `[data-part="${id}"]`,
};

const TAPPABLE = "button, a[href], input, select, textarea, summary, label, [role=\"button\"], [role=\"tab\"], [data-card]";
/** The widths the box is tried at, the widest first: a narrower one fits a narrower gap. */
const WIDTHS = [320, 240, 180];

export class Notes {
  /** Dismissed on this page. The server may not have heard yet. */
  private readonly gone = new Set<string>();
  /** Those a screen reader has been told. */
  private readonly told = new Set<string>();
  private readonly box = el("div", "note");
  private readonly say = el("div", "heard-only note-said");
  private up: { line: string; thing: HTMLElement } | null = null;
  private latest: { ctx: ScreenContext; view: View } | null = null;
  private since: number | null = null;
  private timer = 0;

  constructor(private readonly press: Press) {
    this.say.setAttribute("aria-live", "polite");
    this.box.hidden = true;
    document.body.append(this.box, this.say);
    const again = (): void => { window.setTimeout(() => this.draw(), 0); };
    document.addEventListener("scroll", () => this.draw(), true);
    document.addEventListener("click", again);
    window.addEventListener("resize", again);
  }

  /** The page has been drawn. */
  show(ctx: ScreenContext, view: View): void {
    this.latest = { ctx, view };
    this.draw();
  }

  /** Puts up the note whose turn it is and places it by its thing, or takes the box away. */
  private draw(): void {
    if (!this.latest) return;
    const { ctx, view } = this.latest;
    const waiting = view.notes.filter((n) => !this.gone.has(n.line));
    const found = (n: Note): { n: Note; thing: HTMLElement } | null => {
      const thing = thingOf(view, n);
      return thing ? { n, thing } : null;
    };
    const held = waiting.find((n) => n.line === this.up?.line);
    let next = held ? found(held) : null;
    for (let i = 0; !next && i < waiting.length; i++) next = found(waiting[i]!);
    if (!next) return this.clear();
    // a new one doesn't come up under the finger that has just dismissed the last
    if (next.n.line !== this.up?.line) {
      this.since ??= this.press.now();
      const wait = this.press.wait(this.since);
      if (wait > 0) {
        this.clear();
        window.clearTimeout(this.timer);
        this.timer = window.setTimeout(() => this.draw(), wait);
        return;
      }
      this.fill(ctx, view, next.n);
    }
    this.since = null;
    this.ring(view, next.n, next.thing);
    this.up = { line: next.n.line, thing: next.thing };
    this.place(next.thing);
  }

  private clear(): void {
    this.box.hidden = true;
    this.up?.thing.classList.remove("noted");
  }

  private ring(view: View, n: Note, thing: HTMLElement): void {
    if (this.up && this.up.thing !== thing) this.up.thing.classList.remove("noted");
    thing.classList.toggle("noted", n.beside !== null && view.questions.length === 0);
  }

  private fill(ctx: ScreenContext, view: View, n: Note): void {
    const words = el("p", "note-words");
    words.append(...linked(ctx, view, n.text, n.links));
    this.box.dataset["note"] = n.line;
    this.box.replaceChildren(words, cross(ctx, () => this.dismiss(ctx, n.line)));
    if (!this.told.has(n.line)) this.say.textContent = n.text;
    this.told.add(n.line);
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

  private place(thing: HTMLElement): void {
    const screen = seenScreen();
    const taken = Array.from(document.querySelectorAll<HTMLElement>(TAPPABLE))
      .filter((n) => n !== this.box && !this.box.contains(n)).map(rectOf).filter((r) => r.width > 0 && r.height > 0);
    this.box.hidden = false;
    for (const width of WIDTHS) {
      this.box.style.width = `${Math.min(width, screen.width)}px`;
      const spot = placeBy(rectOf(thing), { width: this.box.offsetWidth, height: this.box.offsetHeight }, screen, taken);
      if (!spot) continue;
      this.box.style.left = `${spot.left}px`;
      this.box.style.top = `${spot.top}px`;
      return;
    }
    this.clear();   // no gap on this screen holds it: it is up when the page has been scrolled to where one does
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
    const lines = view.notes.filter((n) => !this.gone.has(n.line) && n.beside?.to === to && n.beside.id === id).map((n) => n.line);
    if (lines.length === 0) return;
    for (const line of lines) this.gone.add(line);
    ctx.actions.look({ note_ids: lines }).catch(() => undefined);
    window.setTimeout(() => ctx.done(), this.press.wait(this.press.now()));
  }
}

/** The small Dismiss at the top right corner of what it takes away. */
export function cross(ctx: ScreenContext, off: () => void): HTMLButtonElement {
  const button = el("button", "cross", "\u2715");
  button.type = "button";
  button.setAttribute("aria-label", ctx.word("dismiss"));
  button.addEventListener("click", off);
  return button;
}

const rectOf = (n: Element): Box => n.getBoundingClientRect();

/** The screen but for the bars that lie over what scrolls under them (talk/sight.ts). */
function seenScreen(): Box {
  let top = 0, bottom = 0;
  for (const bar of document.querySelectorAll<HTMLElement>(".goal-bar, .tab-bar")) {
    const at = getComputedStyle(bar).position;
    if (at === "fixed") bottom += bar.offsetHeight || 0;
    else if (at === "sticky") top += bar.offsetHeight || 0;
  }
  return { left: 0, top, width: document.documentElement.clientWidth, height: window.innerHeight - top - bottom };
}

/** The note's thing, where it is in sight. A note about nothing that is on a page stands on the home screen. */
function thingOf(view: View, n: Note): HTMLElement | null {
  const loose = !hasPage(view, n);
  const where = loose ? ".home-notes" : THING[n.beside!.to]!(n.beside!.id);
  const screen = seenScreen();
  for (const node of document.querySelectorAll<HTMLElement>(where)) {
    if (node.closest("[hidden], [inert]")) continue;
    const r = rectOf(node);
    if (r.width > 0 && (loose || r.height > 0) && r.top < screen.top + screen.height && r.top + r.height >= screen.top
      && r.left < screen.width && r.left + r.width > 0) return node;
  }
  return null;
}

function hasPage(view: View, { beside }: Note): boolean {
  switch (beside?.to) {
    case "card": return view.cards.some((c) => c.card === beside.id && c.group !== null);
    case "store": return view.stores.some((s) => s.store === beside.id);
    case "question": return view.questions.some((q) => q.question === beside.id);
    case "skill": return view.skills.some((s) => s.skill === beside.id);
    case "part": return PARTS[beside.id]?.(view) === true;
    default: return false;
  }
}

/** Whether each part of a screen that a note can stand beside is on one. */
const PARTS: Readonly<Record<string, (view: View) => boolean>> = {
  mix: (view) => view.days.length > 0 && partOpen(view, "mix"),
  rules: (view) => partOpen(view, "mix") && view.days.some((d) => d.rules.length > 0 || canMake(view, d)),
  coming: () => true,   // head.ts draws it beside a time alone, and it waits for one: it is never loose
};

/** The keyboard goes on from the button before the note, which is mostly the thing it was about. */
function leaveTo(note: HTMLElement): void {
  const all = Array.from(document.querySelectorAll<HTMLElement>("button"));
  const before = all.slice(0, all.findIndex((b) => note.contains(b))).filter((b) => b.offsetParent !== null);
  before.at(-1)?.focus({ preventScroll: true });
}
