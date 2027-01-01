// Plays what the view lists (SC62 to SC65): each new view, tap and change of the page puts what is heard right. When a piece
// of music starts is music.ts's to say.
import type { SoundSwitch } from "../../audio/mute";
import type { PageLike } from "../../audio/page";
import { RESUME_MS } from "../../audio/piece";
import { CUT_MS } from "../../audio/player";
import { notePiece } from "../../telemetry";
import type { Chosen } from "../../prefs/choices";
import type { Turn } from "./caption";
import { begin, claim, FADE_MS, hearing, inOrder, turn, unhearing, type Music, type Reason } from "./music";
import { read, readKept, write, writeKept } from "./kept";
import { pick, type Picked, type Sound } from "./pick";
import type { LevelKind } from "./levels";
import { sampler, type After } from "./sample";
import { Placed } from "./placed";
import { HELD_BREATH } from "./breath";
import type { Speaker } from "./speaker";

export interface PlayingDeps {
  speaker: Speaker;
  mute: SoundSwitch;
  /** What the player has picked in the settings. */
  choices: () => Chosen;
  page: PageLike;
  place: () => string;
  /** Asked for on each use: even naming localStorage can throw. */
  storage: () => Pick<Storage, "getItem" | "setItem">;
  /** Wall-clock milliseconds. */
  now: () => number;
  /** A timer of the page's, for a sample's end. */
  after: After;
  /** From 0 to 1, for the gap between pieces. */
  draw: () => number;
  /** A scene has the page. */
  scene: () => boolean;
  log: (line: string) => void;
  caption: (words: string) => void;
  captionsInTurn: (turns: readonly Turn[]) => void;
}

interface Song {
  /** Its record, by its recordings: another that wants the same ones carries on. */
  record: string;
  recording: string | null;
  /** The recordings heard before this one started. */
  before: readonly string[];
  /** Null while it is being got ready. */
  live: { stop(ms?: number): void } | null;
}

export class Playing {
  private sounds: readonly Sound[] | null = null;
  /** The sounds that have started and are still listed, by id. Null: this device has not kept any yet. */
  private started: Set<string> | null;
  private readonly beds = new Set<string>();
  private readonly shots: { sound: string; cut: () => void }[] = [];
  private music: Music;
  /** Whether what is kept can be written, and so read back. */
  private stored = true;
  private song: Song | null = null;
  /** Since when the page has been hidden or muted. */
  private quietSince: number | null = null;
  private picked: Picked = pick([], "");
  /** The first list of this opening of the page has been taken. */
  private opened = false;

  private readonly samples: ReturnType<typeof sampler>;
  private readonly placed: Placed;

  constructor(private readonly deps: PlayingDeps) {
    this.samples = sampler(deps.speaker, deps.after, () => this.audible() && !this.deps.scene());
    this.started = read(deps);
    this.music = begin(readKept(deps), deps.now(), deps.draw);
    this.placed = new Placed({
      speaker: deps.speaker, after: deps.after, log: deps.log, caption: deps.caption,
      cut: () => this.cutOff(),
      may: (plays) => this.audible() && !(plays === "music" && deps.choices().music === 0),
      order: (recordings) => inOrder(recordings, this.music.kept.heard),
      piece: (recording, on) => {
        notePiece(on ? recording : null);
        if (!on) return;
        this.music.kept = hearing(this.music.kept, recording);
        this.stored = writeKept(this.deps, this.music.kept);
      },
      beds: () => this.put(),
    });
    deps.page.addEventListener("visibilitychange", () => this.changed());
  }

  draw(sounds: readonly Sound[]): void {
    this.sounds = sounds;
    this.placed.listed(sounds);
    this.put();
    this.step();
  }

  /** Lines are about to be shown (cues.ts), with the view's sounds. */
  open(sounds: readonly Sound[], lines: readonly string[]): void {
    if (!this.placed.open(sounds, lines)) return;
    this.samples.stopPiece();
    this.music = claim(this.music, this.deps.choices().plays ?? "sometimes", this.deps.draw);
    this.step();
  }

  show(lines: readonly string[]): void {
    this.placed.show(lines);
  }

  /** Each second: the gap between pieces is time that passes. */
  tick(): void {
    this.lapse();
    this.step();
  }

  /** A tap, the switch, the page hidden or shown, or another place on screen. */
  changed(tap = false): void {
    // a piece cut off too long ends in this, while it is still known since when
    this.deps.speaker.refresh();
    if (this.audible()) this.quietSince = null;
    else { this.quietSince ??= this.deps.now(); this.samples.stop(); }
    this.put();
    this.lapse();
    this.step(tap);
  }

  /** A level was let go: something of its kind to hear it by, where nothing is playing. The buttons' is a press (sound.ts). */
  sample(kind: Exclude<LevelKind, "buttons">): void {
    if (!this.sounds || !this.audible() || this.deps.scene() || this.deps.choices()[kind] === 0 || (kind === "music" && this.placed.claims())) return;
    const { looping, music } = pick(this.sounds, this.deps.place());
    if (looping.some((s) => s.plays === "silence")) return;
    if (kind === "ambience") void this.samples.fire();
    else if (!this.song && music) void this.samples.piece(inOrder(music.recordings, this.music.kept.heard));
  }

  /** Not in step(): lines said on no scene's screen are opened and shown in one go, with no scene on the page. */
  private lapse(): void {
    if (!this.deps.scene()) this.placed.lapse();
  }

  private audible(): boolean {
    return !this.deps.page.hidden && this.deps.mute.get();
  }

  /** Nothing is started while the page is hidden: what is listed then starts when it is shown. */
  private put(): void {
    if (!this.sounds || this.deps.page.hidden) return;
    this.picked = pick(this.sounds, this.deps.place(), this.placed.beds());
    const heard = new Set(this.picked.starting.map((s) => s.sound));
    const placed = new Set(this.sounds.filter((s) => s.place !== null).map((s) => s.sound));
    const hushed = this.picked.looping.some((s) => s.plays === "silence");
    this.cut((sound) => !heard.has(sound) && (hushed || placed.has(sound)));
    if (hushed) this.samples.stop();
    this.putBeds();
    this.putStarting(this.sounds);
  }

  private cut(which: (sound: string) => boolean): void {
    for (let i = this.shots.length - 1; i >= 0; i--) {
      if (which(this.shots[i]!.sound)) this.shots.splice(i, 1)[0]!.cut();
    }
  }

  /** What goes waits for what comes to be ready, so that the two cross. */
  private putBeds(): void {
    const picked = this.picked;
    const recordings = picked.looping.flatMap((s) => s.recordings);
    void Promise.all(recordings.map((r) => this.deps.speaker.load("bed", r))).then((ready) => {
      // a later list has its own turn
      if (this.picked !== picked) return;
      for (const recording of this.beds) {
        if (recordings.includes(recording)) continue;
        this.beds.delete(recording);
        this.deps.speaker.bed(recording, false);
      }
      recordings.forEach((recording, i) => {
        if (!ready[i] || this.beds.has(recording)) return;
        this.beds.add(recording);
        this.deps.speaker.bed(recording, true);
      });
    });
  }

  private step(tap = false): void {
    if (!this.sounds) return;
    this.deps.speaker.under(this.deps.scene());
    const { record, music } = pick(this.sounds, this.deps.place());
    const hushed = record !== null && music !== record;
    // another look at the game on this device may have heard one since
    if (this.stored) this.music.kept = readKept(this.deps) ?? this.music.kept;
    const next = turn(this.music, {
      at: this.deps.now(), inSight: !this.deps.page.hidden, muted: !this.deps.mute.get() || this.deps.choices().music === 0, every: this.deps.choices().plays ?? "sometimes", hushed, claimed: this.placed.claims(), scene: this.deps.scene(), tap,
      record: record?.recordings.join(" ") ?? null, playing: this.song?.record ?? null,
    }, this.deps.draw);
    this.music = next.music;
    this.stored = writeKept(this.deps, this.music.kept);
    if (next.stop) this.fade(this.placed.claims() ? "placed" : hushed ? "silence" : "record");
    if (next.start) void this.play(record!.recordings, next.start);
  }

  /** One recording, once, to its end. One that is missing is passed over. */
  private async play(recordings: readonly string[], reason: Reason): Promise<void> {
    const song: Song = this.song = { record: recordings.join(" "), recording: null, before: this.music.kept.heard, live: null };
    for (const recording of inOrder(recordings, this.music.kept.heard)) {
      if (!await this.deps.speaker.load("music", recording)) continue;
      if (this.song !== song || !this.audible() || this.deps.choices().music === 0 || this.deps.scene()) break;
      this.samples.stopPiece();
      song.live = this.deps.speaker.music(recording, () => this.ended(song));
      if (!song.live) break;
      song.recording = recording;
      notePiece(recording);
      this.music.kept = hearing(this.music.kept, recording);
      this.stored = writeKept(this.deps, this.music.kept);
      this.deps.log(`event=music.start reason=${reason} piece=${recording}`);
      return;
    }
    if (this.song === song) this.song = null;
  }

  private ended(song: Song): void {
    if (this.song !== song) return;
    this.song = null;
    notePiece(null);
    this.unheard(song);
    this.deps.log(`event=music.end reason=${this.cutOff() ? "cut" : "done"} piece=${song.recording}`);
  }

  /** Cut off for too long, a piece is ended as sound comes back. */
  private cutOff(): boolean {
    return this.quietSince !== null && this.deps.now() - this.quietSince > RESUME_MS;
  }

  /** A piece that ends with the music's level at 0 has not been heard, and may come again. */
  private unheard(song: Song): void {
    if (this.deps.choices().music !== 0) return;
    this.music.kept = unhearing(this.music.kept, song.recording!, song.before);
    this.stored = writeKept(this.deps, this.music.kept);
  }

  private fade(reason: "placed" | "record" | "silence"): void {
    const song = this.song!;
    this.song = null;
    if (!song.live) return;
    notePiece(null);
    this.unheard(song);
    song.live.stop(FADE_MS);
    this.deps.log(`event=music.end reason=${reason} piece=${song.recording}`);
  }

  /** What is new in the list: its caption, and for a once sound its one time. A device that has kept nothing yet takes
   * what it is first given as old, so a new phone on an old save doesn't play the whole story at once. Of the once sounds
   * that are new as the page opens, only the last plays: its caption first, then the others' in turn. */
  private putStarting(sounds: readonly Sound[]): void {
    const started = this.started ?? new Set(sounds.map((s) => s.sound));
    const fresh = this.picked.starting.filter((s) => !started.has(s.sound));
    const listed = new Set(sounds.map((s) => s.sound));
    this.started = new Set([...started, ...fresh.map((s) => s.sound)].filter((id) => listed.has(id)));
    write(this.deps, this.started);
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
        void this.deps.speaker.load("shot", recording).then((ready) => {
          // before the first tap this waits, and may no longer be wanted
          if (!ready || !this.audible() || !this.picked.once.some((o) => o.sound === s.sound)) return;
          const voice = this.deps.speaker.music(recording, () => undefined, 0, "shot");
          if (voice) this.shots.push({ sound: s.sound, cut: () => voice.stop(CUT_MS) });
        });
      }
    }
  }
}
