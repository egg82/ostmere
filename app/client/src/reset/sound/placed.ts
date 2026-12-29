// The sounds placed on a scene's lines (SC62): each starts with the line that the player is shown, and never by its condition.
// Its piece is the scene's only music.
import { BED_FADE_MS } from "./beds";
import type { Turn } from "./caption";
import { FADE_MS, FAR_DB, NEAR_MS } from "./music";
import type { Sound } from "./pick";
import type { Kind, Speaker } from "./speaker";

export interface PlacedDeps {
  speaker: Speaker;
  /** The sound is on, and the level for one that plays this way is up, or doesn't stop it starting. */
  may: (plays: Sound["plays"]) => boolean;
  /** What is over now was cut off by hiding or muting. */
  cut: () => boolean;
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
const FAR = 10 ** (-FAR_DB / 20);

interface Voice { recording: string; stop(ms: number): void; level(to: number, ms: number): void }

interface Hung {
  sound: Sound;
  /** Its recordings that are there, once the files have come. */
  ready: string[] | null;
  loading: Promise<string[]>;
  started: boolean;
  /** Started and not yet ended. */
  on: boolean;
  /** Started from an earlier line, and not yet come near. */
  far: boolean;
  voices: Voice[];
}

const some = (named: readonly string[], lines: readonly string[]) => named.some((n) => lines.includes(n));
const how = (plays: Sound["plays"]): Kind => plays === "bed" ? "bed" : plays === "music" ? "music" : "shot";
const event = (plays: Sound["plays"]) => plays === "music" ? "music" : "sound";
/** A piece of music that has the scene: hung for its line, or playing. */
const holds = (h: Hung) => h.sound.plays === "music" && (h.on || !h.started);

export class Placed {
  /** By the record's id, for as long as the page is open: none starts twice. */
  private readonly hung = new Map<string, Hung>();

  constructor(private readonly deps: PlacedDeps) {}

  /** True where a piece of music has newly taken the scene. */
  open(sounds: readonly Sound[], lines: readonly string[]): boolean {
    let taken = false;
    this.lapse(lines);
    for (const sound of sounds) {
      if (!sound.placed || sound.recordings.length === 0 || !some(sound.placed.on_line, lines) || this.hung.has(sound.sound)) continue;
      if (sound.plays === "music") {
        for (const other of this.hung.values()) if (holds(other)) this.drop(other);
        taken = true;
      }
      this.hang(sound);
    }
    return taken;
  }

  /** What still waits for its line waits no more, save for a line of `keep`: its scene has gone, or another's lines have come. */
  lapse(keep: readonly string[] = []): void {
    for (const [id, hung] of this.hung) if (!hung.started && !some(hung.sound.placed!.on_line, keep)) this.hung.delete(id);
  }

  show(lines: readonly string[]): void {
    for (const hung of this.hung.values()) {
      const placed = hung.sound.placed!;
      let fresh = false;
      if (!hung.started && some(placed.on_line, lines)) { this.start(hung, "line"); fresh = true; }
      else if (!hung.started && some(placed.far_line, lines) && hung.sound.plays !== "bed" && this.deps.may(hung.sound.plays)) this.start(hung, "far_line");
      else if (hung.far && some(placed.on_line, lines)) this.near(hung);
      if (hung.on && placed.off_line && lines.includes(placed.off_line)) {
        const end = () => this.end(hung, "off_line", placed.cut ? 0 : hung.sound.plays === "bed" ? BED_FADE_MS : FADE_MS);
        if (fresh) this.deps.after(end, HEARD_FIRST_MS);
        else end();
      }
    }
  }

  /** A view's sounds. A bed with no off_line is there while its record holds: past its lines it is listed with none of them,
   * and it goes when it isn't listed. */
  listed(sounds: readonly Sound[]): void {
    const there = new Set(sounds.map((s) => s.sound));
    for (const [id, hung] of this.hung) {
      if (hung.sound.plays !== "bed" || hung.sound.placed!.off_line !== null || !hung.started || there.has(id)) continue;
      this.hung.delete(id);
      this.end(hung, "record", BED_FADE_MS);
    }
    for (const sound of sounds) {
      if (sound.plays !== "bed" || sound.placed?.on_line.length !== 0 || sound.recordings.length === 0 || this.hung.has(sound.sound)) continue;
      this.start(this.hang(sound), "record");
    }
  }

  /** A piece of music has the scene, or is playing out after it. */
  claims(): boolean {
    return [...this.hung.values()].some(holds);
  }

  /** The beds that are on. */
  beds(): Sound[] {
    return [...this.hung.values()].filter((h) => h.on && h.sound.plays === "bed").map((h) => h.sound);
  }

  private hang(sound: Sound): Hung {
    const recordings = sound.plays === "music" ? this.deps.order(sound.recordings) : sound.recordings;
    const loading = Promise.all(recordings.map(async (r) => await this.deps.speaker.load(how(sound.plays), r) ? [r] : []))
      .then((got) => got.flat());
    const hung: Hung = { sound, loading, ready: null, started: false, on: false, far: false, voices: [] };
    void loading.then((ready) => { hung.ready = ready; });
    this.hung.set(sound.sound, hung);
    return hung;
  }

  /** Another piece takes the scene: this one fades, or never starts. */
  private drop(hung: Hung): void {
    hung.started = true;
    this.end(hung, "placed", FADE_MS);
  }

  private near(hung: Hung): void {
    hung.far = false;
    if (!hung.on) return;
    for (const voice of hung.voices) {
      voice.level(1, NEAR_MS);
      this.deps.log(`event=${event(hung.sound.plays)}.near reason=line piece=${voice.recording}`);
    }
  }

  private start(hung: Hung, reason: "line" | "far_line" | "record"): void {
    hung.started = true;
    hung.far = reason === "far_line";
    if (!this.deps.may(hung.sound.plays)) return;
    hung.on = true;
    if (hung.sound.caption !== null) this.deps.caption(hung.sound.caption);
    if (hung.ready) this.begin(hung, hung.ready, `reason=${reason}`);
    else void hung.loading.then((ready) => {
      if (!hung.on) return;
      if (this.deps.may(hung.sound.plays)) this.begin(hung, ready, reason === "record" ? "reason=record" : `reason=${reason} late=true`);
      else hung.on = false;
    });
  }

  private begin(hung: Hung, ready: readonly string[], why: string): void {
    const { plays } = hung.sound;
    if (plays === "bed") {
      this.deps.beds();
      for (const r of ready) this.deps.log(`event=sound.start ${why} piece=${r}`);
      return;
    }
    // of a piece of music's recordings one plays, and a sound's are its parts
    for (const recording of plays === "music" ? ready.slice(0, 1) : ready) {
      const voice = this.deps.speaker.music(recording, () => this.done(hung, recording), 0, plays === "music" ? "music" : "shot");
      if (!voice) continue;
      if (hung.far) voice.level(FAR, 0);
      hung.voices.push({ recording, stop: (ms) => voice.stop(ms), level: (to, ms) => voice.level(to, ms) });
      if (plays === "music") this.deps.piece(recording, true);
      this.deps.log(`event=${event(plays)}.start ${why} piece=${recording}`);
    }
    if (hung.voices.length === 0) hung.on = false;
  }

  private done(hung: Hung, recording: string): void {
    if (!hung.on) return;
    hung.voices = hung.voices.filter((v) => v.recording !== recording);
    hung.on = hung.voices.length > 0;
    this.over(hung, recording, this.deps.cut() ? "cut" : "done");
  }

  private end(hung: Hung, reason: string, ms: number): void {
    if (!hung.on) return;
    hung.on = false;
    if (hung.sound.plays === "bed") {
      for (const recording of hung.ready ?? []) this.over(hung, recording, reason);
      this.deps.beds();
      return;
    }
    for (const voice of hung.voices.splice(0)) {
      voice.stop(ms);
      this.over(hung, voice.recording, reason);
    }
  }

  private over(hung: Hung, recording: string, reason: string): void {
    const { plays } = hung.sound;
    if (plays === "music") this.deps.piece(recording, false);
    this.deps.log(`event=${event(plays)}.end reason=${reason} piece=${recording}`);
  }
}
