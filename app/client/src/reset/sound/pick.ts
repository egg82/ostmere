// Which of the view's sounds are to be heard (SC62, SC63). Which hold, and their order, is the server's.
import type { Wire } from "../../api/reset";

export type Sound = Wire["Sound"];

export interface Picked {
  /** The first two beds of the list, and a silence that has recordings of its own. */
  looping: Sound[];
  music: Sound | null;
  /** The record that holds here, whether or not a silence has taken it away. */
  record: Sound | null;
  once: Sound[];
  /** Everything that starts, for captions. */
  starting: Sound[];
}

export function pick(sounds: readonly Sound[], place: string): Picked {
  let here = sounds.filter((s) => s.place === null || s.place === place);
  const record = here.find((s) => s.plays === "music") ?? null;
  const hush = here.find((s) => s.plays === "silence");
  if (hush) here = here.filter((s) => s === hush || hush.keeps.includes(s.sound));
  const beds = here.filter((s) => s.plays === "bed").slice(0, 2);
  const music = here.find((s) => s.plays === "music") ?? null;
  const once = here.filter((s) => s.plays === "once");
  const looping = hush ? [hush, ...beds] : beds;
  return { looping, music, record, once, starting: [...looping, ...(music ? [music] : []), ...once] };
}
