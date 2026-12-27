// A note is never taller than the room between the bars that are off limits (925). One that no scroll could make room for beside its
// thing is cut to the room there is: its words scroll, its cross stays, and the last line in sight is cut through.
import { type Box, roomFor, type Round } from "./place";

/** The least height that is worth cutting a note to: two crosses. */
const LEAST = 88;

export const wordsOf = (box: HTMLElement): HTMLElement => box.querySelector<HTMLElement>(".note-words")!;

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
