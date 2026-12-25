// The server's word on how things would stand, asked while the player edits. An answer is shown only if none to a later question was.
import type { Wire } from "../../api/reset";
import type { Action, Actions } from "../shell/actions";

const EVERY_MS = 150;
const AGAIN_MS = 2000;

export class Forecast {
  after: Wire["Preview"] | null = null;
  refused: Wire["Refused"] | null = null;
  /** What is shown isn't yet the answer to the last thing asked. */
  waiting = false;
  private asked = 0;
  private answered = 0;
  private next: Action[] | null = null;
  private resting = false;
  /** The last thing to try, and the one that `after` answers. */
  private wanted: string | null = null;
  private got: string | null = null;

  /** `asSaved`: this one asks about the mix as saved, which the server keeps apart from the one about the mix as edited. */
  constructor(private readonly actions: Actions, private readonly changed: () => void, private readonly asSaved = false) {}

  /** `after` isn't the answer to the last thing to try: it has no number to show for it. */
  get pending(): boolean {
    return this.wanted !== this.got;
  }

  /** What to try now, or nothing: then things stand as they are. The first is asked at once, and while it goes on, the newest a few times a second. */
  try(trying: Action[] | null): void {
    this.wanted = trying && JSON.stringify(trying);
    if (trying === null) {
      this.got = null;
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
      (got) => { this.heard(mine, trying, got); },
      () => { this.heard(mine, trying, null); },
    );
  }

  /** With no answer to the last question, it is asked again. */
  private again(mine: number, trying: Action[]): void {
    window.setTimeout(() => {
      if (mine !== this.asked || this.next !== null) return;
      this.next = trying;
      this.waiting = true;
      this.ask();
    }, AGAIN_MS);
  }

  /** A server still catching up is asked again once it has caught up. */
  private async foretold(trying: Action[]): Promise<Wire["Preview"] | Wire["Refused"]> {
    for (;;) {
      const got = await this.actions.preview(trying, this.asSaved) ?? await this.actions.open();
      if (got) return got;
    }
  }

  private heard(mine: number, trying: Action[], got: Wire["Preview"] | Wire["Refused"] | null): void {
    if (mine < this.answered) return;
    this.answered = mine;
    this.got = got?.kind === "preview" ? JSON.stringify(trying) : null;
    if (got === null) this.again(mine, trying);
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
