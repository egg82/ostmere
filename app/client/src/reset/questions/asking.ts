// Which question the player has open, whether the list is, and what the last answer took. It outlives the screens: the scene that
// follows an answer takes the page, and what was there is there again after it.
import type { Wire } from "../../api/reset";
import { Layer } from "../../ui/back";
import type { View } from "../shell/screen";

/** An open question, or an answer that can still be changed. */
export type Asked = Wire["Question"] | Wire["Changeable"];

export const isChange = (q: Asked): q is Wire["Changeable"] => !("asked_days" in q);

export class Asking {
  /** The answer just given, until the player dismisses it or opens another question. */
  given: Wire["Answer"] | null = null;
  /** The question the player was on isn't open any more, until they dismiss that or open another. */
  gone = false;
  /** The questions opened one over another, each with its own step back. */
  private readonly stack: { id: string; layer: Layer }[] = [];
  private list = false;
  private readonly waiting = new Layer(() => { this.list = false; this.redraw(); });

  /** The tab the last question was opened from: what its answer took is told there and nowhere else (SC17). */
  from: string | null = null;
  /** What is picked and not confirmed, by question, and what of it the player saw (SC2). It claims nothing. */
  readonly picks = new Map<string, { answer: string; saw: string }>();

  /** `tab`: the one that is up. */
  constructor(private readonly redraw: () => void, private readonly tab: () => string | null) {}

  get listed(): boolean {
    return this.list;
  }

  /** The one on top. Null: none is open. */
  get current(): string | null {
    return this.stack.at(-1)?.id ?? null;
  }

  /** Those open, the first opened first. */
  get ids(): string[] {
    return this.stack.map((q) => q.id);
  }

  has(id: string): boolean {
    return this.stack.some((q) => q.id === id);
  }

  open(id: string): void {
    this.given = null;
    this.gone = false;
    this.from = this.tab();
    if (this.current !== id) {
      const layer = new Layer(() => { this.drop(layer); this.redraw(); });
      this.stack.push({ id, layer });
      layer.set(true);
    }
    this.redraw();
  }

  openList(): void {
    this.list = true;
    this.waiting.set(true);
    this.redraw();
  }

  closeList(): void {
    this.list = false;
    this.waiting.set(false);
    this.redraw();
  }

  /** Closes the question on top, `given` if it was answered. */
  close(given: Wire["Answer"] | null = null): void {
    this.given = given;
    const top = this.stack.at(-1);
    if (top) this.drop(top.layer);
    this.redraw();
  }

  /** The player went to a card: nothing stays open over it. */
  closeAll(): void {
    for (const q of [...this.stack].reverse()) this.drop(q.layer);
    this.list = false;
    this.waiting.set(false);
  }

  /** The question that is open, as it is in this view. One that has gone from the view is closed. */
  asked(view: View): Asked | null {
    const top = this.stack.at(-1);
    if (!top) return null;
    const found = [...view.questions, ...view.changeable].find((q) => q.question === top.id) ?? null;
    if (!found) {
      this.gone = true;
      this.drop(top.layer);
      return this.asked(view);
    }
    return found;
  }

  private drop(layer: Layer): void {
    const at = this.stack.findIndex((q) => q.layer === layer);
    if (at >= 0) this.stack.splice(at, 1);
    layer.set(false);
  }
}
