// The server's word on how things would stand, asked while the player edits. An answer is shown only if none to a later question was.
import type { Wire } from "../../api/reset";
import type { Action, Actions } from "../shell/actions";

const EVERY_MS = 150;

export class Forecast {
  after: Wire["Preview"] | null = null;
  refused: Wire["Refused"] | null = null;
  /** What is shown isn't yet the answer to the last thing asked. */
  waiting = false;
  private asked = 0;
  private answered = 0;
  private next: Action[] | null = null;
  private resting = false;

  /** `asSaved`: this one asks about the mix as saved, which the server keeps apart from the one about the mix as edited. */
  constructor(private readonly actions: Actions, private readonly changed: () => void, private readonly asSaved = false) {}

  /** What to try now, or nothing: then things stand as they are. The first is asked at once, and while it goes on, the newest a few times a second. */
  try(trying: Action[] | null): void {
    if (trying === null) {
      this.next = null;
      this.answered = ++this.asked;
      this.take(null, null);
      return;
    }
    this.next = trying;
    this.waiting = true;
    if (!this.resting) this.ask();
  }

  private ask(): void {
    const trying = this.next;
    if (!trying) return;
    this.next = null;
    const mine = ++this.asked;
    this.resting = true;
    window.setTimeout(() => { this.resting = false; this.ask(); }, EVERY_MS);
    this.foretold(trying).then(
      (got) => { this.heard(mine, got); },
      () => { this.heard(mine, null); },
    );
  }

  /** A server still catching up is asked again once it has caught up. */
  private async foretold(trying: Action[]): Promise<Wire["Preview"] | Wire["Refused"]> {
    for (;;) {
      const got = await this.actions.preview(trying, this.asSaved) ?? await this.actions.open();
      if (got) return got;
    }
  }

  private heard(mine: number, got: Wire["Preview"] | Wire["Refused"] | null): void {
    if (mine < this.answered) return;
    this.answered = mine;
    if (got?.kind === "refused") this.take(null, got);
    else this.take(got, null);
  }

  private take(after: Wire["Preview"] | null, refused: Wire["Refused"] | null): void {
    this.after = after;
    this.refused = refused;
    this.waiting = this.next !== null || this.answered < this.asked;
    this.changed();
  }
}
