// The town as it was, while the server works through the time away (SC55): its picture and its name, no number of the game's, nothing
// to tap. The words stand where the goal will and the picture where a scene's does, so what comes next takes their places.
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { Pictured } from "../scene/picture";
import { scrollPage } from "../frame/scroll";
import type { Art } from "./art";
import type { Sent } from "./held";
import { wordIn } from "./words";

/** An open that is over before this never says a word: the words' room is empty till then, so nothing moves when they come. */
export const SAID_AFTER_MS = 1200;

/** How long the server may be catching up before the page that is up gives way to the town as it was. */
export const BRIEF_MS = 2000;

class AsItWas {
  readonly node = el("main", "town-screen as-it-was");
  private readonly words = el("p", "away-said");
  private readonly name = el("h1", "screen-title");
  private readonly picture: Pictured;
  private readonly from: number;
  private sent: Wire["CatchingUp"];
  private readonly later: number;

  /** `saidAfter`: ms until the words come. */
  constructor(art: Art, sent: Wire["CatchingUp"], saidAfter = SAID_AFTER_MS) {
    this.sent = sent;
    this.from = sent.reached_at;
    this.picture = new Pictured(art);
    this.words.setAttribute("role", "status");
    this.node.append(this.words, this.picture.node, this.name);
    this.later = window.setTimeout(() => { this.said = true; this.say(); }, saidAfter);
  }

  private said = false;

  draw(sent: Wire["CatchingUp"]): void {
    this.sent = sent;
    setText(this.name, sent.town);
    this.picture.draw(sent.picture, null);
    if (this.said) this.say();
  }

  end(): void {
    window.clearTimeout(this.later);
    this.node.remove();
  }

  /** How much of the time away is done since the page first asked. Never all of it: then it is over. */
  private say(): void {
    const { reached_at: at, until_at: to } = this.sent;
    const share = to > this.from ? Math.min(99, Math.max(0, Math.floor((100 * (at - this.from)) / (to - this.from)))) : 0;
    setText(this.words, wordIn(this.sent, "catching_up", { percent: String(share) }));
  }
}

/** Puts the town as it was over the page. `under` and `back`: the page goes, and is there again. */
export class Cover {
  private town: AsItWas | null = null;
  /** Runs while the server is catching up and the page still stands. */
  private lasting: number | undefined;

  constructor(private readonly root: HTMLElement, private readonly art: Art, private readonly under: () => void, private readonly back: () => void) {}

  get up(): boolean {
    return this.town !== null;
  }

  draw(sent: Wire["CatchingUp"], saidAfter?: number): void {
    if (!this.town) {
      this.town = new AsItWas(this.art, sent, saidAfter);
      this.under();
      this.root.prepend(this.town.node);
      this.root.setAttribute("aria-busy", "true");
      scrollPage(0);
    }
    this.town.draw(sent);
  }

  /** Most often it is over at once: the page stays, drawn by `stand`, and only gives way if it lasts. `latest`: what the server last
   * sent, or null while the page can't be left. */
  wait(stand: () => void, latest: () => Sent | null): void {
    const { lasting } = this;
    this.lasting = undefined;   // the draw doesn't end it
    stand();
    this.lasting = lasting ?? window.setTimeout(() => {
      this.lasting = undefined;
      const now = latest();
      if (now?.kind === "catching_up") this.draw(now, 0);
    }, BRIEF_MS);
  }

  off(): void {
    window.clearTimeout(this.lasting);
    this.lasting = undefined;
    if (!this.town) return;
    this.town.end();
    this.town = null;
    this.root.removeAttribute("aria-busy");
    this.back();
  }
}
