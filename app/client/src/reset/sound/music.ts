// When a piece of music starts, and which (SC62): for its record, for a return or after a gap, and for nothing else.
// Apart from the playing: each step is a function of what was, what is now and the draw for the gap.

import type { Chosen } from "../../prefs/choices";

/** How often music plays, as the settings have it (SC79). */
export type Every = NonNullable<Chosen["plays"]>;

// The owner sets these by ear.
/** Away this long, and the next visit is a return. */
export const AWAY_MS = 4 * 60 * 60_000;
/** A return's piece comes this long after the visit's first tap. */
export const RETURN_MS = 20_000;
/** The least and the most quiet, in sight, from the end of one piece to the next. Seldom: no piece starts for a gap. */
export const GAPS: Readonly<Record<Every, readonly [number, number] | null>> = {
  seldom: null,
  sometimes: [8 * 60_000, 15 * 60_000],
  often: [2 * 60_000, 4 * 60_000],
};
/** A sound that is far off before its line is this much down, and comes near over this long at it. */
export const FAR_DB = 8;
export const NEAR_MS = 3000;
/** A piece whose record no longer holds fades out over this long. */
export const FADE_MS = 4000;
/** After such a fade, the new record's piece waits this long. */
export const AFTER_FADE_MS = 5000;

/** The most that one step counts as time in sight: a machine that slept has not been looked at. */
const STEP_MS = 2000;

export type Reason = "record" | "return" | "gap";

/** What the device keeps. */
export interface Kept {
  /** When the page was last in sight. */
  seen: number;
  /** The time in sight still to pass before the gap's piece. */
  quiet: number;
  /** The recordings heard, the latest last. */
  heard: readonly string[];
  /** The choice the quiet was drawn under. None kept: Sometimes. */
  every?: Every;
}

export interface Music {
  kept: Kept;
  /** The record that held at the last step. Undefined: there has been no step. */
  record: string | null | undefined;
  /** A reason that has come and not yet started its piece. `from` null: it waits for a tap. */
  owed: { reason: "record" | "return"; from: number | null } | null;
  /** No record's piece before this: a fade is going. */
  clear: number;
  at: number;
  inSight: boolean;
  /** A piece was playing at the last step, or began with it: the time since is not all quiet. */
  busy: boolean;
  tapped: boolean;
}

export interface Now {
  at: number;
  inSight: boolean;
  /** The sound is off, or the music's level is at 0. */
  muted: boolean;
  every: Every;
  /** A silence that doesn't keep the record. */
  hushed: boolean;
  /** A placed piece has the scene. */
  claimed: boolean;
  scene: boolean;
  tap: boolean;
  /** The picked record, by its recordings. */
  record: string | null;
  /** The record of the piece that is playing, or being got ready. */
  playing: string | null;
}

function gap(draw: () => number, every: Every): number {
  // under Seldom no piece starts for it, and leaving Seldom draws it anew
  const [least, most] = GAPS[every] ?? GAPS.sometimes!;
  return least + draw() * (most - least);
}

/** An opening of the page. A device that has kept nothing has not been away. */
export function begin(kept: Kept | null, at: number, draw: () => number): Music {
  return { kept: kept ?? { seen: at, quiet: gap(draw, "sometimes"), heard: [] }, record: undefined, owed: null, clear: 0, at, inSight: false, busy: false, tapped: false };
}

/** `stop`: the piece that is playing is to fade out. `start`: one is to begin, for this reason. A reason that comes while the
 * page is hidden, muted or hushed lapses, but for a record that came to hold out of sight; one that comes under a scene or
 * before the first tap waits for it. */
export function turn(music: Music, now: Now, draw: () => number): { music: Music; start: Reason | null; stop: boolean } {
  const busy = now.playing !== null;
  const counted = music.inSight && !music.busy ? Math.min(now.at - music.at, STEP_MS) : 0;
  const stop = busy && (now.claimed || now.playing !== now.record || now.hushed);
  const clear = stop ? now.at + FADE_MS + AFTER_FADE_MS : music.clear;
  const silent = !now.inSight || now.muted || now.hushed || now.claimed;
  const tapped = music.tapped || now.tap;
  let { owed } = music;
  if (now.inSight && now.at - music.kept.seen >= AWAY_MS) owed = { reason: "return", from: null };
  // one that comes to hold out of sight has not been taken yet: it is new when the page is seen
  const record = now.inSight ? now.record : music.record;
  if (music.record !== undefined && record !== music.record) {
    if (record !== null) owed = { reason: "record", from: clear };
    else if (owed?.reason === "record") owed = null;
  }
  if (silent) owed = null;
  if (owed?.from === null && now.tap) owed = { reason: owed.reason, from: now.at + RETURN_MS };

  const free = !busy && !now.scene && tapped && !silent && now.record !== null;
  // a choice that has changed takes the quiet that is running
  let quiet = (music.kept.every ?? "sometimes") === now.every ? Math.max(0, music.kept.quiet - counted) : gap(draw, now.every);
  let start: Reason | null = null;
  if (owed) {
    if (owed.from !== null && now.at >= owed.from) {
      if (free) start = owed.reason;
      // a return is for the visit's start: a piece already going is that
      else if (busy && owed.reason === "return") owed = null;
    }
  } else if (quiet === 0 && !busy && GAPS[now.every]) {
    if (free) start = "gap";
    else if (silent || now.record === null) quiet = gap(draw, now.every);
  }
  if (start) { owed = null; quiet = gap(draw, now.every); }
  const seen = now.inSight || music.inSight ? now.at : music.kept.seen;
  return { music: { kept: { ...music.kept, seen, quiet, every: now.every }, record, owed, clear, at: now.at, inSight: now.inSight, busy: busy || now.claimed || start !== null, tapped }, start, stop };
}

/** A placed piece takes its scene: what was owed lapses, and the gap, drawn anew, runs from the piece's end. */
export const claim = (music: Music, every: Every, draw: () => number): Music =>
  ({ ...music, owed: null, busy: true, kept: { ...music.kept, quiet: gap(draw, every) } });

/** A record's recordings in the order to try them: the one heard longest ago first, so never the same twice running. */
export const inOrder = (recordings: readonly string[], heard: readonly string[]): string[] =>
  [...recordings].sort((a, b) => heard.indexOf(a) - heard.indexOf(b));

export const hearing = (kept: Kept, recording: string): Kept =>
  ({ ...kept, heard: [...kept.heard.filter((r) => r !== recording), recording] });

/** One that ended unheard is where it was among the heard before it started, if it was there at all. */
export function unhearing(kept: Kept, recording: string, before: readonly string[]): Kept {
  const heard = kept.heard.filter((r) => r !== recording), was = before.indexOf(recording);
  if (was >= 0) heard.splice(was, 0, recording);
  return { ...kept, heard };
}
