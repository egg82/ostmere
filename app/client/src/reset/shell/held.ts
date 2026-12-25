// The one place that holds what the server sent. Screens are functions of it.
import type { Wire } from "../../api/reset";

/** The save, or the town as it was while the server works through the time away. */
export type Sent = Wire["Shown"] | Wire["CatchingUp"];

export class Held {
  private got: Sent | null = null;
  private sent: Sent | null = null;
  private last: Wire["View"] | null = null;
  private onScreen: Wire["View"] | null = null;
  private readonly heard: ((sent: Sent) => void)[] = [];
  /** When the page may be told: not while something in it is being pressed (the shell says; work/press.ts). */
  tellWhen: (tell: () => void) => void = (tell) => { tell(); };

  /** What the page was last told. */
  get latest(): Sent | null {
    return this.sent;
  }

  /** The last view the page was told, so what a press is made against. */
  get told(): Wire["View"] | null {
    return this.onScreen;
  }

  /** The last there was: the page stands at it while the server is catching up. */
  get view(): Wire["View"] | null {
    return this.last;
  }

  take(sent: Sent): void {
    this.got = sent;
    if (sent.kind === "view") this.last = sent.view;
    this.tellWhen(this.tell);
  }

  private readonly tell = (): void => {
    const sent = this.sent = this.got!;
    this.onScreen = this.last;
    for (const f of this.heard) f(sent);
  };

  onChange(f: (sent: Sent) => void): void {
    this.heard.push(f);
  }
}
