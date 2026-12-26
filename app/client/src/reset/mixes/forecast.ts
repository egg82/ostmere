// The server's word on how things would stand, asked while the player edits. An answer is shown only if none to a later question was.
import type { Wire } from "../../api/reset";
import type { Action, Actions } from "../shell/actions";

const EVERY_MS = 150;
const AGAIN_MS = 2000;

/** Sends what one of them has to ask, or null: nothing now. */
type Send = () => Promise<void> | null;

/** One preview is out at a time, of all that share a way: the rest wait in the order they came. */
export class Way {
  private out = false;
  private readonly waiting = new Set<Send>();

  join(send: Send): void {
    this.waiting.add(send);
    this.go();
  }

  private go(): void {
    if (this.out) return;
    for (const send of this.waiting) {
      this.waiting.delete(send);
      const sent = send();
      if (!sent) continue;
      this.out = true;
      void sent.finally(() => { this.out = false; this.go(); });
      return;
    }
  }
}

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
  constructor(private readonly actions: Actions, private readonly changed: () => void, private readonly asSaved = false, private readonly way = new Way()) {}

  /** `after` isn't the answer to the last thing to try: it has no number to show for it. */
  get pending(): boolean {
    return this.wanted !== this.got;
  }

  /** What to try now, or nothing: then things stand as they are. The first is asked at once, and then the newest, once its way is free. */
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
    this.way.join(this.send);
  }

  private readonly send: Send = () => {
    const trying = this.next;
    if (!trying || this.resting) return null;
    this.next = null;
    const mine = ++this.asked;
    this.resting = true;
    window.setTimeout(() => { this.resting = false; if (this.next) this.way.join(this.send); }, EVERY_MS);
    return this.foretold(trying).then(
      (got) => { this.heard(mine, trying, got); },
      () => { this.heard(mine, trying, null); },
    );
  };

  /** With no answer to the last question, it is asked again. */
  private again(mine: number, trying: Action[]): void {
    window.setTimeout(() => {
      if (mine !== this.asked || this.next !== null) return;
      this.next = trying;
      this.waiting = true;
      this.way.join(this.send);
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
    const asked = JSON.stringify(trying);
    if (asked !== this.wanted) return; // the newest is waiting for the way
    this.next = null; // it is this one, if it was asked again
    this.got = got?.kind === "preview" ? asked : null;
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
