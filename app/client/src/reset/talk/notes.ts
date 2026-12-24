// The notes nobody has dismissed (SC53). A note stands in the page right after the thing it is about, so it covers nothing: a screen
// that draws one of the things asks for the notes beside it. One about nothing on a page is on the home screen. A note goes with its
// cross, or when its thing is used: every tap and every done action comes here.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { canMake } from "../mixes/rules/rulenew";
import type { Action } from "../shell/actions";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import type { Press } from "../work/press";
import { linked } from "./leads";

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

export class Notes {
  /** Dismissed on this page. The server may not have heard yet. */
  private readonly gone = new Set<string>();
  /** The places that have been filled once: a new page's notes come with it, and only a later change waits. */
  private readonly filled = new WeakSet<HTMLElement>();
  private readonly waiting = new WeakMap<HTMLElement, { since: number; timer: number }>();

  constructor(private readonly press: Press) {}

  /** The notes beside this thing. */
  beside(ctx: ScreenContext, view: View, to: Beside, id: string): HTMLElement[] {
    return this.nodes(ctx, view, (n) => n.beside?.to === to && n.beside.id === id);
  }

  /** The notes about a store, for when the stores are folded away and their tile stands for them. */
  ofStores(ctx: ScreenContext, view: View): HTMLElement[] {
    return this.nodes(ctx, view, (n) => n.beside?.to === "store" && hasPage(view, n));
  }

  /** The first note about nothing that is on a page: one at a time, the next when it is dismissed. */
  loose(ctx: ScreenContext, view: View): HTMLElement[] {
    const [first] = this.left(view, (n) => !hasPage(view, n));
    return first ? [this.node(ctx, view, first, () => this.loose(ctx, view))] : [];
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

  /** What is used without a tap: the countdown that has gone. */
  heard(ctx: ScreenContext, view: View): void {
    if (!counting(view)) this.used(ctx, view, "part", "coming");
  }

  /** This thing has been used: its note counts as dismissed. */
  used(ctx: ScreenContext, view: View, to: Used, id: string): void {
    const lines = this.left(view, (n) => n.beside?.to === to && n.beside.id === id).map((n) => n.line);
    if (lines.length === 0) return;
    for (const line of lines) this.gone.add(line);
    ctx.actions.look({ note_ids: lines }).catch(() => undefined);
    window.setTimeout(() => ctx.done(), this.press.wait(this.press.now()));
  }

  /** Puts `nodes` in `host`, unless the same notes are there: what is in focus stays so. Nothing moves under a finger (press.ts). */
  put(host: HTMLElement, nodes: HTMLElement[]): void {
    const held = this.waiting.get(host);
    if (held) window.clearTimeout(held.timer);
    this.waiting.delete(host);
    const lines = (all: Element[]): string => all.map((n) => (n as HTMLElement).dataset["note"]).join(" ");
    const since = held?.since ?? this.press.now(), wait = this.filled.has(host) ? this.press.wait(since) : 0;
    this.filled.add(host);
    if (lines(Array.from(host.children)) === lines(nodes)) return;
    if (wait === 0) host.replaceChildren(...nodes);
    else this.waiting.set(host, { since, timer: window.setTimeout(() => this.put(host, nodes), wait) });
  }

  private nodes(ctx: ScreenContext, view: View, which: (n: Note) => boolean): HTMLElement[] {
    return this.left(view, which).map((n) => this.node(ctx, view, n));
  }

  private left(view: View, which: (n: Note) => boolean): Note[] {
    return view.notes.filter((n) => !this.gone.has(n.line) && which(n));
  }

  private node(ctx: ScreenContext, view: View, n: Note, next: () => HTMLElement[] = () => []): HTMLElement {
    const node = el("div", "note");
    const words = el("p", "note-words");
    node.dataset["note"] = n.line;
    const off = cross(ctx, () => {
      this.gone.add(n.line);
      ctx.actions.look({ note_ids: [n.line] }).catch(() => undefined);   // one that doesn't arrive is up again the next time
      leaveTo(node);
      node.replaceWith(...next());
    });
    words.append(...linked(ctx, view, n.text, n.links));
    node.append(words, off);
    return node;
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

function counting(view: View): boolean {
  return view.coming !== null || view.opened !== null;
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
  coming: counting,
};

/** The keyboard goes on from the button before the note, which is mostly the thing it was about. */
function leaveTo(note: HTMLElement): void {
  const all = Array.from(document.querySelectorAll<HTMLElement>("button"));
  const before = all.slice(0, all.findIndex((b) => note.contains(b))).filter((b) => b.offsetParent !== null);
  before.at(-1)?.focus({ preventScroll: true });
}
