// The one place that holds what the server sent. Screens are functions of it.
import type { Wire } from "../../api/reset";

/** The save, or the town as it was while the server works through the time away. */
export type Sent = Wire["Shown"] | Wire["CatchingUp"];

export class Held {
  private sent: Sent | null = null;
  private last: Wire["View"] | null = null;
  private readonly heard: ((sent: Sent) => void)[] = [];

  get latest(): Sent | null {
    return this.sent;
  }

  /** The last there was: the page stands at it while the server is catching up. */
  get view(): Wire["View"] | null {
    return this.last;
  }

  take(sent: Sent): void {
    this.sent = sent;
    if (sent.kind === "view") this.last = sent.view;
    for (const f of this.heard) f(sent);
  }

  onChange(f: (sent: Sent) => void): void {
    this.heard.push(f);
  }
}
