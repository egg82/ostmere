// The story at the seam between the art and the controls (docs/design/opening-screen/attention.md, "One column of attention").
// The head, at the art's top: the Camp bar, the chips (an icon from the tone, the word, and under it what the chip
// costs; each once its cure is on screen, game/page/shown.ts), the permanent bonuses the player carries (a feature with a
// label) behind one count (ui/story/keptbonuses.ts), and the book, dotted when it arrives, until the journal's first entry moves it into the Book. The Book (ui/book/book.ts) holds the chronicle and
// the journal; its tab is dotted when a line left the strip before the player touched anything after it showed. The story strip, off the art: the newest story lines that fit (game/book/chronicle.ts, inStrip), whole and oldest
// first, the older dimmer, in room kept for the tallest story line the content can write (Content.line_infos, laid out
// unseen in the strip's one cell; ui/story/stripfit.ts counts how many fit, at least the newest). The Feedback button
// (feedback.ts) opens the tester's sheet from the panel's foot. Every line, every rule's start and let-go and every fight
// goes to the chronicle (ui/book/chroniclesheet.ts) with its game second, kind and cause. Lines arrive in (at, seq) order with
// each Step; their text is the content's. The aim (ui/story/aim.ts) is the story's too. ui/story/headseat.ts seats the head, the
// aim and the strip.
import type { JournalDay, LogLine, Mention, View, WrittenLine } from "../../api/types";
import { DayMentions } from "../../game/town/people";
import { awayLines, liveLines, pastLines, type Placement } from "../../game/book/awaylines";
import { entries, lostPool, poolLine, type Window } from "../../game/ledger/fights";
import { toppedSince } from "../../game/skills/prestige";
import { jobLine, newJobs } from "../../game/town/newjobs";
import { readingMs } from "../../game/story/reading";
import type { Catalog } from "../../game/page/catalog";
import { shownChips } from "../../game/page/shown";
import { UI } from "../../game/page/text";
import { AimLine } from "./aim";
import { CampBar } from "./camp";
import { bandItem, drawLevels } from "./chipnode";
import { KeptBonuses } from "./keptbonuses";
import { el, keyed } from "../dom";
import { FeedbackSheet } from "../settings/feedback";
import { Book } from "../book/book";
import { Journal } from "../book/journal";
import { ChronicleSheet } from "../book/chroniclesheet";
import { chipHints } from "../../game/hands/hints";
import { markNew, unmark } from "../feedback/fresh";
import { fitting } from "./stripfit";
import type { Part, PartContext } from "../part";
import { inStrip, type Carried, type EntryKind, type Past } from "../../game/book/chronicle";
import { causeWords } from "../../game/book/chronwords";
import { ruleEntries } from "../../game/rules/rulerows";

const TOUCHES = ["pointerdown", "keydown"] as const;
const KEEP = 200;

export class Story implements Part {
  /** The story strip: the newest lines that fit its room, whole (ui/story/headseat.ts seats it under the art). */
  readonly root = el("section", "strip");
  /** The Camp bar and chips: on the art's top, or just above the art on a phone (ui/story/headseat.ts seats it). */
  readonly head = el("div", "scene-head");
  private readonly chips = el("div", "chips");
  private readonly kept: KeptBonuses;
  private readonly aimLine: AimLine;
  private readonly lines = el("ol", "lines");
  private readonly roomCell = el("div", "strip-room");
  /** The Feedback button: Screen seats it at the panel's foot. */
  readonly feedbackButton: HTMLButtonElement;
  private readonly camp: CampBar;
  private readonly chronicle: ChronicleSheet;
  /** The rule entries already in the chronicle, by id (game/rules/rulerows.ts). */
  private readonly ruled = new Set<string>();
  private readonly journal: Journal;
  /** The Book: the chronicle, the journal and the pages Screen adds (Done). */
  readonly book: Book;
  /** When the player last touched the page (performance.now()). */
  private touchedAt = -Infinity;
  private chipRows = new Map<string, { node: HTMLElement }>();
  private seen: View | null = null;
  /** Chips whose mark the player touched this page session. */
  private readonly touchedChips = new Set<string>();
  /** The game second of the latest view or line: what a line the page words itself is stamped with. */
  private nowAt = 0;
  /** When each line in the strip was first seen shown (performance.now()); a line drawn still, not new, has no entry. */
  private readonly shownAt = new WeakMap<Element, number>();
  /** The lines written so far with their game seconds, oldest first (KEEP at most): what a redrawn screen restores. */
  readonly keys: Past[] = [];
  private readonly mentions = new DayMentions();

  /** `showAsks`: what the chronicle's count of waiting asks opens (ui/asks/asks.ts); `leaveBook`: what leaving the Book's view
   * for them shows (the Tasks tab). */
  constructor(private readonly ctx: PartContext, showAsks: () => void = () => undefined, leaveBook: () => void = () => undefined) {
    this.camp = new CampBar(ctx);
    this.aimLine = new AimLine(ctx);
    this.chronicle = new ChronicleSheet(ctx.catalog, ctx.keeps, showAsks, () => this.book.leave());
    this.book = new Book(ctx.catalog, this.chronicle, leaveBook);
    this.journal = new Journal(ctx, this.book.tab);
    this.journal.seat(this.book.page(this.journal));
    this.lines.setAttribute("aria-live", "polite");
    this.book.tab.addEventListener("click", () => unmark(this.book.tab));
    for (const t of TOUCHES) document.addEventListener(t, () => { this.touchedAt = performance.now(); }, { capture: true });
    const feedback = new FeedbackSheet(ctx);
    this.feedbackButton = feedback.button;
    this.kept = new KeptBonuses(ctx.catalog, (node, id) => ctx.arrivals.arrive(node, "feature", id));
    this.chips.append(this.kept.root);
    this.head.append(this.camp.root, this.chips);
    this.root.append(this.room(), this.lines, this.book.sheet, feedback.root);
  }

  /** Every story line the content can write (a day's mention among them), unseen in the strip's one cell with the shown line: the cell is as tall as
   * the tallest of them at the strip's width, so no line is cut and none arriving changes the strip's height. */
  private room(): HTMLElement {
    const room = this.roomCell;
    room.setAttribute("aria-hidden", "true");
    const { content, text } = this.ctx.catalog;
    const bands = [...content.people?.came ?? [], ...content.people?.went ?? []].flatMap((b) => b.keys);   // a day's mention
    const texts = new Set([...content.line_infos.filter((l) => inStrip(l.kind)).map((l) => l.key), ...bands].map((k) => text.get(k)).filter((t) => t));
    room.append(...[...texts].map((t) => el("span", "", t)));
    return room;
  }

  /** Written days a Step or Opened carried: the journal's days pages hold them from the next update. */
  written(days: readonly JournalDay[]): void {
    this.journal.written(days);
  }

  /** The lines written so far, the journal's written days and the writer's lines: what a redrawn screen restores. */
  get carried(): Carried {
    return { past: [...this.keys], days: this.journal.writtenDays, written: this.mentions.written };
  }

  update(view: View, prev: View | null): void {
    const { catalog } = this.ctx;
    this.nowAt = Math.max(this.nowAt, view.at);
    this.chronicle.seen(this.nowAt, view);
    this.chronicle.waiting(view.offers.filter((o) => o.answer === null).length);
    const carried = catalog.content.feature_infos.filter((f) => f.label_key && catalog.unlocked(view, "feature", f.feature));
    this.journal.update(view);
    const book = catalog.content.journal?.feature;
    const items = [...shownChips(catalog, view).map((c) => `chip:${c}`), ...carried.filter((f) => f.feature === book && !this.journal.shown).map((f) => `keep:${f.feature}`)];
    this.kept.update(carried.filter((f) => f.feature !== book));
    this.chipRows = keyed(this.chips, items, (k) => k, this.chipRows, (k) => ({ node: bandItem(this.ctx, k) }));
    this.seen = view;
    drawLevels(catalog, this.chips, view, view.at);
    this.hintChips(view);
    this.camp.update(view);
    this.aimLine.update(view);
    this.fightLines(view, prev);
    this.topLines(view, prev);
    this.jobLines(view, prev);
    this.ruleLines(view);
  }

  /** Each rule's latest start and let-go the chronicle does not hold yet (game/rules/rulerows.ts). */
  private ruleLines(view: View): void {
    for (const { id, entry } of ruleEntries(this.ctx.catalog, view, this.ctx.ruleRuns())) {
      if (this.ruled.has(id)) continue;
      this.ruled.add(id);
      this.chronicle.add(entry);
    }
  }

  /** A job first offered to a person of the town since the last view: one line for the step, never a count (game/town/newjobs.ts). */
  private jobLines(view: View, prev: View | null): void {
    const said = jobLine(this.ctx.catalog, view, newJobs(this.ctx.catalog, prev, view));
    if (said !== null) this.say(said, `job:${view.at}`, "story", null);
  }

  /** A skill that reached its phase's top since the last view: one line, saying how long ago when that was a return
   * (contract/goals/prestige-phases.txt, "PRESTIGE PHASES"), never what the wait missed. It takes its turn like the step's other lines. */
  private topLines(view: View, prev: View | null): void {
    const { text, format } = this.ctx.catalog;
    for (const { skill, at } of toppedSince(prev, view)) {
      const name = this.ctx.catalog.skillLabel(skill);
      this.say(view.at - at >= 60 ? text.fill(UI.prestigeReached, { skill: name, d: format.duration(view.at - at) })
        : text.fill(UI.prestigeReachedNow, { skill: name }), `top:${skill}:${at}`, "level", null);
    }
  }

  /** What fights happened since the last view, as chronicle entries under their runner: each fight of a window its own entry
   * (the shuffle-bag labels, each worded from its runner's pool when it has one), a long window one summary line
   * (game/ledger/fights.ts). They take their turns in the arrival queue with the step's other lines. */
  private fightLines(view: View, prev: View | null): void {
    const { catalog } = this.ctx;
    const { text } = catalog;
    const save = this.ctx.saveId();
    const standing = (runner: string) => catalog.content.standing_infos.find((a) => a.action === runner);
    const name = (runner: string): string => catalog.runnerLabel(runner, view);
    const fight = (runner: string) => catalog.cards.get(runner)?.fight ?? standing(runner)?.fight ?? null;
    const causes: Array<string | null> = [];   // each entry's cause, in the order entries() words them: a pool's line
    const one = (runner: string, kind: "won" | "lost", k: number): string => {   // names no runner, ui.fight.* does
      const pool = kind === "won" ? fight(runner)?.won_line_keys ?? [] : lostPool(fight(runner));
      causes.push(pool.length > 0 ? name(runner) : null);
      if (pool.length > 0) return text.get(poolLine(save, runner, kind, pool, k));
      return text.fill(kind === "won" ? UI.fightWon : UI.fightLost, { runner: name(runner) });
    };
    const words = {
      won: (runner: string, k: number) => one(runner, "won", k),
      lost: (runner: string, k: number) => one(runner, "lost", k),
      since: (w: Window) => { causes.push(null); return text.fill(UI.fightSince,
        { fought: String(w.fought), won: String(w.fought - w.lost), lost: String(w.lost), runner: name(w.runner) }); },
    };
    entries(save, prev, view, words).forEach((said, i) => this.say(said, `fight:${view.at}:${i}`, "fight", causes[i] ?? null));
  }

  /** A line the page words itself, in the chronicle, and in the strip when its kind is story, taking its turn there in
   * the arrival queue. */
  private say(said: string, id: string, kind: EntryKind, cause: string | null): void {
    this.chronicle.add({ text: said, at: this.nowAt, kind, cause });
    if (!inStrip(kind)) return;
    const item = el("li", "", said);
    this.lines.append(item);
    this.ctx.arrivals.line([item], id, readingMs(said));
  }

  /** The aim's line: Screen seats it above the art. */
  get aim(): HTMLElement {
    return this.aimLine.root;
  }

  tick(t: number): void {
    if (this.seen) drawLevels(this.ctx.catalog, this.chips, this.seen, t);
    this.camp.tick(t);
    this.trim();
  }

  /** Each line's node in the strip, in order (null: a key with no text, or a line not for the strip). `queued`: the
   * arrival queue paces them. `away`: a return's lines, placed by game/book/awaylines.ts. */
  append(lines: LogLine[], queued = false, away: { view: View; prev: View | null } | null = null): Array<HTMLElement | null> {
    const where = away ? awayLines(this.ctx.catalog, lines, away.view, away.prev) : liveLines(this.ctx.catalog, lines);
    return this.place(lines.map((l) => l.key), true, queued, where, lines.map((l) => l.at));
  }

  appendKeys(keys: string[], animate = true, queued = false): Array<HTMLElement | null> {
    return this.place(keys, animate, queued, keys.map((): Placement => "band"), keys.map(() => this.nowAt));
  }

  /** Lines drawn still before the first view, each at the second it landed at (a kept return's placed as it was,
   * game/book/awaylines.ts pastLines), the written days a redrawn screen carries, and the writer's lines the save
   * opened with, which word their days from the first line drawn (a save opened, a screen redrawn). */
  restore(past: Past[], days: readonly JournalDay[], written: readonly WrittenLine[] = []): void {
    for (const t of this.mentions.use(written)) this.roomCell.append(el("span", "", t));
    this.journal.written(days);
    this.place(past.map((p) => p.key), false, false, pastLines(this.ctx.catalog, past, this.ctx.keeps.visits()), past.map((p) => p.at));
  }

  private place(keys: string[], animate: boolean, queued: boolean, where: Placement[], ats: number[]): Array<HTMLElement | null> {
    const batch = new Map<string, HTMLElement>();   // this call's strip line of each day's mention
    const nodes = keys.map((key, i) => {
      const told = this.ctx.catalog.mention(key);
      if (told && where[i] !== "none") return this.mentioned(key, told, ats[i]!, animate, where[i] === "chronicle", batch);
      const text = this.ctx.catalog.text.get(key);
      if (!text || where[i] === "none") return null;
      const at = ats[i]!;
      const kind = this.ctx.catalog.lineKind(key);
      this.chronicle.add({ text, at, kind, cause: causeWords(this.ctx.catalog, this.ctx.catalog.lineCause(key)), person: this.ctx.catalog.tellsPerson(key) });
      this.keys.push({ key, at });
      if (where[i] === "chronicle" || !inStrip(kind)) return null;
      const item = el("li", animate ? "" : "still", text);
      this.lines.append(item);
      return item;
    });
    if (!queued) this.trim();   // queued lines are not held yet: the trim waits for tick()
    if (this.keys.length > KEEP) this.keys.splice(0, this.keys.length - KEEP);
    return nodes;
  }

  /** A mention line, counted into its day's mention: one chronicle entry at the day's first second and one strip line,
   * reworded as the day counts more (contract/town/people.txt, "PEOPLE"). Its strip line, or null when this call already drew the
   * day's (reworded in place) or it is for the chronicle only. */
  private mentioned(key: string, told: Mention, at: number, animate: boolean, stripless: boolean, batch: Map<string, HTMLElement>): HTMLElement | null {
    this.keys.push({ key, at });
    const got = this.mentions.count(this.ctx.catalog, this.ctx.saveId(), key, told, at);
    if (got === null) return null;
    if (got.was) this.chronicle.replace(got.was, got.entry);
    else this.chronicle.add(got.entry);
    const drawn = batch.get(got.id);
    if (drawn) drawn.textContent = got.entry.text;
    if (drawn || stripless) return null;
    const item = el("li", animate ? "" : "still", got.entry.text);
    this.lines.append(item);
    batch.set(got.id, item);
    return item;
  }

  /** The strip shows the newest lines that have shown, as many as fit its room whole: a line that no longer fits goes
   * (the arrival queue held each back for the reading time of the one before); lines still waiting their turn stay. A
   * line that goes with no touch from the player since it showed may not have been read: Book gets its dot. */
  private trim(): void {
    const now = performance.now();
    const shown = [...this.lines.children].filter((n) => !n.classList.contains("held"));
    for (const n of shown) if (!this.shownAt.has(n) && !n.classList.contains("still")) this.shownAt.set(n, now);
    const spans = shown.map((n) => n.getBoundingClientRect());
    const keep = fitting(spans, this.roomCell.getBoundingClientRect().height);
    for (const gone of shown.slice(0, shown.length - keep)) {
      const since = this.shownAt.get(gone);
      if (since !== undefined && this.touchedAt < since && !this.book.shown) markNew(this.book.tab, () => {});
      gone.remove();
    }
  }

  /** A quiet mark on the chip a rule could answer (game/hands/hints.ts), until it is touched: a switch's, once for the account; a
   * chip card's, once a page session. */
  private hintChips(view: View): void {
    const { catalog, keeps } = this.ctx;
    const hints = chipHints(catalog, view, keeps, this.ctx.lesson(), this.ctx.repeats().switches, this.ctx.endBehind());
    for (const [key, row] of this.chipRows) {
      if (!key.startsWith("chip:")) continue;
      const hint = hints.find((h) => `chip:${h.chip}` === key);
      const chip = key.slice("chip:".length);
      if (hint && !this.touchedChips.has(chip)) markNew(row.node, () => { this.touchedChips.add(chip); if (hint.switch) keeps.keepSwitchOffered(hint.switch); });
      else unmark(row.node);
    }
  }
}
