// The strip's lines that came while a note lay over it (notes.ts): the strip was inert then, so a screen reader wasn't told of them.
import { el } from "../../ui/dom";

const linesOn = (strip: HTMLElement): Element[] => Array.from(strip.querySelector(".lines")?.children ?? []);

export class Passed {
  readonly node = el("div", "heard-only note-passed");
  private covered = new Set<Element>();

  constructor() {
    this.node.setAttribute("aria-live", "polite");
  }

  /** The strip as the note takes it. */
  cover(strip: HTMLElement): void {
    this.covered = new Set(linesOn(strip));
  }

  /** The note has given it back: says what is new on it, but for what a scene's own screen read out (frame/strip.ts). */
  tell(strip: HTMLElement): void {
    const said = linesOn(strip).filter((n) => !this.covered.has(n) && n.getAttribute("aria-live") !== "off").map((n) => {
      const who = n.querySelector(".name") ?? n.querySelector(".who");
      const words = n.querySelector(".words .heard-only") ?? n.querySelector(".words, .goes");
      return el("p", "", [who?.textContent, words?.textContent].filter(Boolean).join(": "));
    });
    if (said.length > 0) this.node.replaceChildren(...said);
  }
}
