// Which question the player has open, whether the list is, and what the last answer took. It outlives the screens: the scene that
// follows an answer takes the page, and what was there is there again after it.
import type { Wire } from "../../api/reset";
import { Layer } from "../../ui/back";
import type { View } from "../shell/screen";

/** An open question, or an answer that can still be changed. */
export type Asked = Wire["Question"] | Wire["Changeable"];

export const isChange = (q: Asked): q is Wire["Changeable"] => !("asked_at" in q);

export class Asking {
  /** The answer just given, until the player dismisses it or opens another question. */
  given: Wire["Answer"] | null = null;
  /** The question the player was on isn't open any more, until they dismiss that or open another. */
  gone = false;
  private id: string | null = null;
  private list = false;
  private readonly question = new Layer(() => { this.id = null; this.redraw(); });
  private readonly waiting = new Layer(() => { this.list = false; this.redraw(); });

  constructor(private readonly redraw: () => void) {}

  get listed(): boolean {
    return this.list;
  }

  open(id: string): void {
    this.id = id;
    this.given = null;
    this.gone = false;
    this.question.set(true);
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

  /** Closes the question, `given` if it was answered. */
  close(given: Wire["Answer"] | null = null): void {
    this.id = null;
    this.given = given;
    this.question.set(false);
    this.redraw();
  }

  /** The question that is open, as it is in this view. One that has gone from the view is closed. */
  asked(view: View): Asked | null {
    if (this.id === null) return null;
    const found = [...view.questions, ...view.changeable].find((q) => q.question === this.id) ?? null;
    if (!found) {
      this.id = null;
      this.gone = true;
      this.question.set(false);
    }
    return found;
  }
}
