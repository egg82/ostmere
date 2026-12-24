// The notes nobody has dismissed (SC53). A note stands in the page right after the thing it is about, so it covers nothing: a screen
// that draws a card, a store or a question asks for the notes beside it. One about nothing on a page is on the home screen.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { linked } from "./leads";

type Note = Wire["Note"];
type Beside = "card" | "store" | "question" | "skill";

export class Notes {
  /** Dismissed on this page. The server may not have heard yet. */
  private readonly gone = new Set<string>();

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

/** Puts `nodes` in `host`, unless the same notes are there: what is in focus stays so. */
export function putNotes(host: HTMLElement, nodes: HTMLElement[]): void {
  const lines = (all: Element[]): string => all.map((n) => (n as HTMLElement).dataset["note"]).join(" ");
  if (lines(Array.from(host.children)) !== lines(nodes)) host.replaceChildren(...nodes);
}

function hasPage(view: View, { beside }: Note): boolean {
  switch (beside?.to) {
    case "card": return view.cards.some((c) => c.card === beside.id && c.group !== null);
    case "store": return view.stores.some((s) => s.store === beside.id);
    case "question": return view.questions.some((q) => q.question === beside.id);
    case "skill": return view.skills.some((s) => s.skill === beside.id);
    default: return false;
  }
}

/** The keyboard goes on from the button before the note, which is mostly the thing it was about. */
function leaveTo(note: HTMLElement): void {
  const all = Array.from(document.querySelectorAll<HTMLElement>("button"));
  const before = all.slice(0, all.findIndex((b) => note.contains(b))).filter((b) => b.offsetParent !== null);
  before.at(-1)?.focus({ preventScroll: true });
}
