// The sounds placed on a scene's lines (SC62): each starts with the line that the player is shown, and never by its condition.
import { BED_FADE_MS } from "./beds";
import type { Turn } from "./caption";
import { FADE_MS } from "./music";
import type { Sound } from "./pick";
import type { Kind, Speaker } from "./speaker";

export interface PlacedDeps {
  speaker: Speaker;
  /** The sound is on, and the level for one that plays this way is up, or doesn't stop it starting. */
  may: (plays: Sound["plays"]) => boolean;
  /** The recording heard longest ago first. */
  order: (recordings: readonly string[]) => readonly string[];
  /** A piece of music has begun, or is over. */
  piece: (recording: string, on: boolean) => void;
  /** A bed has joined or left those that are to loop. */
  beds: () => void;
  after: (fn: () => void, ms: number) => void;
  log: (line: string) => void;
  caption: (words: string, turns?: readonly Turn[]) => void;
}

/** One that shows its end with its start is under way this long before it ends. */
const HEARD_FIRST_MS = 100;

interface Voice { stop(ms: number): void }

interface Hung {
  sound: Sound;
  /** Its recordings that are there, once the files have come. */
  ready: string[] | null;
  loading: Promise<string[]>;
  started: boolean;
  /** Started and not yet ended. */
  on: boolean;
  voices: Voice[];
}

const some = (named: readonly string[], lines: readonly string[]) => named.some((n) => lines.includes(n));
const how = (plays: Sound["plays"]): Kind => plays === "bed" ? "bed" : plays === "music" ? "music" : "shot";

export class Placed {
  /** By the record's id, for as long as the page is open: none starts twice. */
  private readonly hung = new Map<string, Hung>();

  constructor(private readonly deps: PlacedDeps) {}

  open(sounds: readonly Sound[], lines: readonly string[]): void {
    for (const sound of sounds) {
      if (!sound.placed || !some(sound.placed.on_line, lines) || this.hung.has(sound.sound)) continue;
      const recordings = sound.plays === "music" ? this.deps.order(sound.recordings) : sound.recordings;
      const loading = Promise.all(recordings.map(async (r) => await this.deps.speaker.load(how(sound.plays), r) ? [r] : []))
        .then((got) => got.flat());
      const hung: Hung = { sound, loading, ready: null, started: false, on: false, voices: [] };
      void loading.then((ready) => { hung.ready = ready; });
      this.hung.set(sound.sound, hung);
    }
  }

  show(lines: readonly string[]): void {
    for (const hung of this.hung.values()) {
      const placed = hung.sound.placed!;
      let fresh = false;
      if (!hung.started && some(placed.on_line, lines)) { this.start(hung); fresh = true; }
      if (hung.on && placed.off_line && lines.includes(placed.off_line)) {
        const end = () => this.end(hung, "off_line", placed.cut ? 0 : hung.sound.plays === "bed" ? BED_FADE_MS : FADE_MS);
        if (fresh) this.deps.after(end, HEARD_FIRST_MS);
        else end();
      }
    }
  }

  /** The beds that are on. */
  beds(): Sound[] {
    return [...this.hung.values()].filter((h) => h.on && h.sound.plays === "bed").map((h) => h.sound);
  }

  private start(hung: Hung): void {
    hung.started = true;
    if (!this.deps.may(hung.sound.plays)) return;
    hung.on = true;
    if (hung.sound.caption !== null) this.deps.caption(hung.sound.caption);
    if (hung.ready) this.begin(hung, hung.ready, "");
    else void hung.loading.then((ready) => { if (hung.on && this.deps.may(hung.sound.plays)) this.begin(hung, ready, " late=true"); });
  }

  private begin(hung: Hung, ready: readonly string[], late: string): void {
    const { plays } = hung.sound;
    if (plays === "bed") {
      this.deps.beds();
      for (const r of ready) this.deps.log(`event=sound.start reason=line${late} piece=${r}`);
      return;
    }
    // of a piece of music's recordings one plays, and a sound's are its parts
    for (const recording of plays === "music" ? ready.slice(0, 1) : ready) {
      const voice = this.deps.speaker.music(recording, () => this.done(hung, recording), 0, how(plays) === "music" ? "music" : "shot");
      if (!voice) continue;
      hung.voices.push(voice);
      if (plays === "music") this.deps.piece(recording, true);
      this.deps.log(`event=${plays === "music" ? "music" : "sound"}.start reason=line${late} piece=${recording}`);
    }
    if (hung.voices.length === 0) hung.on = false;
  }

  private done(hung: Hung, recording: string): void {
    if (!hung.on) return;
    hung.on = false;
    const music = hung.sound.plays === "music";
    if (music) this.deps.piece(recording, false);
    this.deps.log(`event=${music ? "music" : "sound"}.end reason=done piece=${recording}`);
  }

  private end(hung: Hung, reason: string, ms: number): void {
    if (!hung.on) return;
    hung.on = false;
    for (const voice of hung.voices.splice(0)) voice.stop(ms);
    const music = hung.sound.plays === "music";
    for (const recording of (hung.ready ?? []).slice(0, music ? 1 : undefined)) {
      if (music) this.deps.piece(recording, false);
      this.deps.log(`event=${music ? "music" : "sound"}.end reason=${reason} piece=${recording}`);
    }
    if (hung.sound.plays === "bed") this.deps.beds();
  }
}
