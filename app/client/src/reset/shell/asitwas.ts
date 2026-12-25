// The town as it was, while the server works through the time away (SC55): its picture and its name, no number of the game's, nothing
// to tap. The words stand where the goal will and the picture where a scene's does, so what comes next takes their places.
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { Pictured } from "../scene/picture";
import type { Art } from "./art";
import { wordIn } from "./words";

/** An open that is over before this never says a word: the words' room is empty till then, so nothing moves when they come. */
export const SAID_AFTER_MS = 1200;

export class AsItWas {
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
