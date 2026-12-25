// Plays what the view lists (SC62 to SC65): each new view, tap and change of the page puts what is heard right.
import type { SoundSwitch } from "../../audio/mute";
import type { PageLike } from "../../audio/page";
import type { Turn } from "./caption";
import { pick, type Picked, type Sound } from "./pick";
import { HELD_BREATH } from "./breath";
import type { Speaker } from "./speaker";

export interface PlayingDeps {
  speaker: Speaker;
  mute: SoundSwitch;
  page: PageLike;
  place: () => string;
  /** Asked for on each use: even naming localStorage can throw. */
  storage: () => Pick<Storage, "getItem" | "setItem">;
  caption: (words: string) => void;
  captionsInTurn: (turns: readonly Turn[]) => void;
}

const KEY = "ashfall.reset.sounds";

interface Music {
  /** Its recordings: another record that wants the same ones carries on. */
  key: string;
  recordings: readonly string[];
  next: number;
  missing: Set<string>;
  live: { stop(): void } | null;
  starting: boolean;
}

export class Playing {
  private sounds: readonly Sound[] | null = null;
  /** The sounds that have started and are still listed, by id. Null: this device has not kept any yet. */
  private started: Set<string> | null;
  private readonly beds = new Set<string>();
  private readonly shots: { sound: string; cut: () => void }[] = [];
  private music: Music | null = null;
  private picked: Picked = pick([], "");
  /** The first list of this opening of the page has been taken. */
  private opened = false;

  constructor(private readonly deps: PlayingDeps) {
    this.started = kept(deps);
    deps.page.addEventListener("visibilitychange", () => this.changed());
  }

  draw(sounds: readonly Sound[]): void {
    this.sounds = sounds;
    this.put();
  }

  /** A tap, the switch, the page hidden or shown, or another place on screen. */
  changed(): void {
    this.deps.speaker.refresh();
    if (!this.audible()) this.cut(() => true);
    this.put();
  }

  private audible(): boolean {
    return !this.deps.page.hidden && this.deps.mute.get();
  }

  /** Nothing is started while the page is hidden: what is listed then starts when it is shown. */
  private put(): void {
    if (!this.sounds || this.deps.page.hidden) return;
    this.picked = pick(this.sounds, this.deps.place());
    const heard = new Set(this.picked.starting.map((s) => s.sound));
    const placed = new Set(this.sounds.filter((s) => s.place !== null).map((s) => s.sound));
    const hushed = this.picked.looping.some((s) => s.plays === "silence");
    this.cut((sound) => !heard.has(sound) && (hushed || placed.has(sound)));
    this.putBeds();
    this.putMusic();
    this.putStarting(this.sounds);
  }

  private cut(which: (sound: string) => boolean): void {
    for (let i = this.shots.length - 1; i >= 0; i--) {
      if (which(this.shots[i]!.sound)) this.shots.splice(i, 1)[0]!.cut();
    }
  }

  private wanted(recording: string): boolean {
    return this.picked.looping.some((s) => s.recordings.includes(recording));
  }

  private putBeds(): void {
    for (const recording of this.beds) {
      if (this.wanted(recording)) continue;
      this.beds.delete(recording);
      this.deps.speaker.bed(recording, false);
    }
    for (const recording of this.picked.looping.flatMap((s) => s.recordings)) {
      void this.deps.speaker.load("bed", recording).then((ready) => {
        if (!ready || this.beds.has(recording) || !this.wanted(recording)) return;
        this.beds.add(recording);
        this.deps.speaker.bed(recording, true);
      });
    }
  }

  private putMusic(): void {
    const recordings = this.picked.music?.recordings ?? [];
    const key = recordings.join(" ");
    if (this.music?.key !== key) {
      this.music?.live?.stop();
      this.music = { key, recordings, next: 0, missing: new Set(), live: null, starting: false };
    }
    void this.nextPiece(this.music);
  }

  /** The recordings in turn, each to its end. One that is missing is passed over. */
  private async nextPiece(music: Music): Promise<void> {
    if (music.live || music.starting) return;
    music.starting = true;
    for (let tried = 0; tried < music.recordings.length && this.music === music; tried++) {
      const at = (music.next + tried) % music.recordings.length;
      const recording = music.recordings[at]!;
      if (music.missing.has(recording)) continue;
      if (!await this.deps.speaker.load("music", recording)) { music.missing.add(recording); continue; }
      if (this.music !== music || !this.audible()) break;
      const live = this.deps.speaker.music(recording, () => {
        if (music.live !== live) return;
        music.live = null;
        music.next = at + 1;
        queueMicrotask(() => { if (this.music === music) void this.nextPiece(music); });
      });
      music.live = live;
      break;
    }
    music.starting = false;
  }

  /** What is new in the list: its caption, and for a once sound its one time. A device that has kept nothing yet takes
   * what it is first given as old, so a new phone on an old save doesn't play the whole story at once. Of the once sounds
   * that are new as the page opens, only the last plays: its caption first, then the others' in turn. */
  private putStarting(sounds: readonly Sound[]): void {
    const started = this.started ?? new Set(sounds.map((s) => s.sound));
    const fresh = this.picked.starting.filter((s) => !started.has(s.sound));
    const listed = new Set(sounds.map((s) => s.sound));
    this.started = new Set([...started, ...fresh.map((s) => s.sound)].filter((id) => listed.has(id)));
    keep(this.deps, this.started);
    const once = fresh.filter((s) => s.plays === "once");
    const missed = this.opened ? [] : once.slice(0, -1);
    const played = this.opened ? once : once.slice(-1);
    for (const s of fresh) if (s.caption !== null && s.plays !== "once") this.deps.caption(s.caption);
    if (this.opened) for (const s of played) { if (s.caption !== null) this.deps.caption(s.caption); }
    else this.deps.captionsInTurn([...played, ...missed].flatMap((s) => this.turn(s)));
    this.opened = true;
    if (this.audible()) this.shoot(played);
  }

  private turn({ sound, caption }: Sound): Turn[] {
    return caption === null ? [] : [{ words: caption, listed: () => this.sounds?.some((s) => s.sound === sound) ?? false }];
  }

  /** A recording that two of them want at once plays once. */
  private shoot(sounds: readonly Sound[]): void {
    const taken = new Set(this.picked.looping.flatMap((s) => s.recordings));
    for (const s of sounds) {
      for (const recording of s.recordings.filter((r) => !taken.has(r))) {
        taken.add(recording);
        if (recording === HELD_BREATH) { this.deps.speaker.breathe(); continue; }
        void this.deps.speaker.load("once", recording).then((ready) => {
          // before the first tap this waits, and may no longer be wanted
          if (!ready || !this.audible() || !this.picked.once.some((o) => o.sound === s.sound)) return;
          this.shots.push({ sound: s.sound, cut: this.deps.speaker.once(recording) });
        });
      }
    }
  }
}

function kept(deps: PlayingDeps): Set<string> | null {
  try {
    const held = deps.storage().getItem(KEY);
    return held === null ? null : new Set(JSON.parse(held) as string[]);
  } catch {
    return null;
  }
}

function keep(deps: PlayingDeps, started: ReadonlySet<string>): void {
  try { deps.storage().setItem(KEY, JSON.stringify([...started])); } catch { /* not kept: the next load takes its list as old */ }
}
