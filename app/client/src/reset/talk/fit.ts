// A note is never taller than the room between the bars that are off limits (925). One that no scroll could make room for beside its
// thing is cut to the room there is: its words scroll, its cross stays, and the last line in sight is cut through.
import { type Box, roomFor, type Round } from "./place";

/** The least height that is worth cutting a note to: two crosses. */
const LEAST = 88;

export const wordsOf = (box: HTMLElement): HTMLElement => box.querySelector<HTMLElement>(".note-words")!;

/** Which way each key scrolls. */
const WAY: Readonly<Record<string, number>> = { ArrowUp: -1, PageUp: -1, Home: -1, ArrowDown: 1, PageDown: 1, End: 1, " ": 1 };

/** A key at an end of the words would scroll the page: a browser passes it on, whatever the sheet says of the finger and the wheel. */
export function keepKeys(e: KeyboardEvent): void {
  const words = e.target as HTMLElement, way = e.key === " " && e.shiftKey ? -1 : WAY[e.key];
  if (!way || !words.matches(".long > .note-words")) return;
  if (way < 0 ? words.scrollTop <= 0 : words.scrollTop + words.clientHeight >= words.scrollHeight - 1) e.preventDefault();
}

export function uncut(box: HTMLElement): void {
  box.classList.remove("long");
  const words = wordsOf(box);
  words.style.maxHeight = "";
}

export function cut(box: HTMLElement, by: Box, round: Round): void {
  uncut(box);
  const { most, here } = roomFor(by, box.offsetWidth, round);
  if (box.offsetHeight <= most || here < LEAST) return;
  box.classList.add("long");
  const words = wordsOf(box), line = parseFloat(getComputedStyle(words).lineHeight);
  const room = here - (box.offsetHeight - words.offsetHeight);
  words.style.maxHeight = `${(Math.floor(room / line - 0.5) + 0.5) * line}px`;
  words.setAttribute("tabindex", "0");
}
