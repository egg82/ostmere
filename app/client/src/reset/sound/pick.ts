// Which of the view's sounds are to be heard (SC62, SC63). Which hold, and their order, is the server's.
import type { Wire } from "../../api/reset";
import { BEDS_MOST } from "./beds";

export type Sound = Wire["Sound"];

export interface Picked {
  /** The first beds of the list, after a silence that has recordings of its own, which is one of them. */
  looping: Sound[];
  music: Sound | null;
  /** The record that holds here, whether or not a silence has taken it away. */
  record: Sound | null;
  once: Sound[];
  /** Everything that starts, for captions. */
  starting: Sound[];
}

/** `placed`: the beds that their lines have started. One that is placed on a line is heard by that alone. */
export function pick(sounds: readonly Sound[], place: string, placed: readonly Sound[] = []): Picked {
  let here = sounds.filter((s) => !s.placed && (s.place === null || s.place === place));
  const record = here.find((s) => s.plays === "music") ?? null;
  const hush = here.find((s) => s.plays === "silence");
  if (hush) here = here.filter((s) => s === hush || hush.keeps.includes(s.sound));
  const beds = [...placed, ...here.filter((s) => s.plays === "bed")].slice(0, BEDS_MOST - (hush?.recordings.length ? 1 : 0));
  const music = here.find((s) => s.plays === "music") ?? null;
  const once = here.filter((s) => s.plays === "once");
  const looping = hush ? [hush, ...beds] : beds;
  // a placed bed's start is told by its line, not by the list
  return { looping, music, record, once, starting: [...looping.filter((s) => !s.placed), ...(music ? [music] : []), ...once] };
}
