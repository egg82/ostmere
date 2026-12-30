// The one place that holds what the server sent, and what is asked of it and not answered yet (turn/asked.ts). Screens are functions of
// the one with the other over it; requests are made from the server's own.
import type { Wire } from "../../api/reset";
import { storyNow } from "./clock";
import { type Ask, Asked } from "./turn/asked";
import type { Wish } from "./turn/wishes";

/** The save, or the town as it was while the server works through the time away. */
export type Sent = Wire["Shown"] | Wire["CatchingUp"];

export class Held {
  private got: Sent | null = null;
  private sent: Sent | null = null;
  private last: Wire["View"] | null = null;
  private onScreen: Wire["View"] | null = null;
  private toldAt = 0;
  private readonly asked = new Asked();
  private readonly heard: ((sent: Sent) => void)[] = [];
  /** When the page may be told: not while something in it is being pressed (the shell says; work/press.ts). */
  tellWhen: (tell: () => void) => void = (tell) => { tell(); };

  /** What the page was last told. */
  get latest(): Sent | null {
    return this.sent;
  }

  /** The server's view that the page was last told, with what was asked over it or not: what a press is made against. */
  get told(): Wire["View"] | null {
    return this.onScreen;
  }

  /** The last there was: the page stands at it while the server is catching up. */
  get view(): Wire["View"] | null {
    return this.last;
  }

  /** `answered`: what it is the answer to, which it has in it. */
  take(sent: Sent, answered: Ask | null = null): void {
    this.got = sent;
    if (sent.kind === "view") {
      this.last = sent.view;
      if (answered) this.asked.drop(answered);
    }
    this.tellWhen(this.tell);
  }

  /** Something has been asked for that isn't answered yet. */
  get asking(): boolean { return this.asked.any; }

  /** The page shows it as done from now on, until it is settled. `first`: ahead of what else was asked. */
  ask(wish: Wish, first = false): Ask {
    const ask = { wish, at: this.onScreen ? storyNow(this.onScreen, performance.now() - this.toldAt) : 0, after: null };
    this.asked.add(ask, first);
    this.tellWhen(this.tell);
    return ask;
  }

  /** It was done, refused or lost: the page shows how things stand. */
  settled(ask: Ask): void {
    if (this.asked.drop(ask)) this.tellWhen(this.tell);
  }

  private readonly tell = (): void => {
    if (!this.got) return;
    if (this.onScreen !== this.last) this.toldAt = performance.now();
    this.onScreen = this.last;
    const sent = this.sent = this.got.kind === "view" ? { ...this.got, view: this.asked.over(this.got.view) } : this.got;
    for (const f of this.heard) f(sent);
  };

  onChange(f: (sent: Sent) => void): void {
    this.heard.push(f);
  }
}
