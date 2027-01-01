// Notifications for this device (SC79): the five kinds, each on or off, the absence reminder, its length or Off in one strip, and the
// hours, which are every kind's. Whether this browser and this copy
// can have it at all is read as the page starts; nothing is asked of the server or the player until the row is opened, and each time.
import { httpReminders, type Choice, type Reminder } from "../../../api/reminders";
import { remindersConfig } from "../../../app/pageconfig";
import { browserEnv, current, pushCap, subscribe, zone, type Subscribed } from "../../../app/push";
import { awayKey } from "../../../game/account/reminderkeys";
import { el, keyed, setText } from "../../../ui/dom";
import { rowState, type ReminderDeps } from "../../../ui/settings/reminders";
import { picker } from "../../shell/pick/picker";
import type { ScreenContext } from "../../shell/screen";
import type { WordId } from "../../shell/words";
import { button } from "./row";

const BROWSER: ReminderDeps = { api: httpReminders, config: remindersConfig, cap: () => pushCap(browserEnv()), current, subscribe, zone };
/** Where the setting starts, not a rule. */
const START = { from: 9, until: 21 };
const HOURS = Array.from({ length: 24 }, (_, h) => h);

/** In the order in which one speaks for all that are due (db/stored/town_news.py, KINDS). */
const FIVE = [
  ["story", "reminders_story"], ["trip", "reminders_trip"], ["project", "reminders_project"], ["hands_free", "reminders_hands"], ["needs", "reminders_needs"],
] as const satisfies readonly (readonly [keyof Reminder, WordId])[];
/** What is on. A kind that a pod of the build before didn't tell is left out, and so left as it is. */
type On = Pick<Reminder, "after_hours" | "send_from_hour" | "send_until_hour"> & Partial<Pick<Reminder, (typeof FIVE)[number][0]>>;
const NONE: On = { after_hours: null, send_from_hour: START.from, send_until_hour: START.until };
const some = (has: On): boolean => has.after_hours !== null || FIVE.some(([kind]) => has[kind]);

type Held = { sub: PushSubscription; keys: Subscribed };

const clock = new Intl.DateTimeFormat("en", { hour: "numeric" });
const hourName = (h: number): string => clock.format(new Date(2000, 0, 1, h));

export class NotifyPart {
  readonly node = el("div", "sm-notify");
  private readonly said = el("p", "sm-note");
  private readonly kinds = el("div", "sm-kinds");
  private readonly five = FIVE.map(([kind, name]) => this.line(kind, name));
  private readonly fiveSaid = el("p", "sm-note");
  private readonly lab = el("p", "sm-lab");
  private readonly strip = el("div", "sm-two");
  private readonly times = el("div", "sm-times");
  private readonly timesLab = el("p", "sm-lab");
  private readonly any = button("sm-unit", () => this.window(true));
  private readonly set = button("sm-unit", () => this.window(false));
  private readonly hours = el("div", "sm-hours");
  private readonly from = picker("sm-hour", (v) => { this.hour.from = Number(v); this.changed(); });
  private readonly until = picker("sm-hour", (v) => { this.hour.until = Number(v); this.changed(); });
  private readonly to = el("span");
  private cells = new Map<string, { node: HTMLButtonElement }>();
  private lengths: number[] = [];
  private on: Held | null = null;
  private has = NONE;
  /** The presses that haven't been answered, the first first. What is shown has them already. */
  private waiting: Partial<On>[] = [];
  /** What the server holds couldn't be read, so nothing is changed before it is. */
  private unread = false;
  /** The presses, one after another: each is worked out from what the one before it left. */
  private last: Promise<void> = Promise.resolve();
  private hour = { ...START };
  private anyTime = false;
  private key = "";
  private failed = false;
  private known = false;
  /** Null until the row has been asked about: what is said on the row, and in it when it can't be had. */
  private state: "ok" | "none" | "install" | "denied" | null = null;

  constructor(private readonly word: ScreenContext["word"], private readonly changedRow: () => void, private readonly deps: ReminderDeps = BROWSER) {
    this.said.setAttribute("role", "status");
    const line = el("div", "sm-line"), both = el("div", "sm-two");
    both.append(this.any, this.set);
    line.append(this.timesLab, both);
    this.hours.append(this.from.node, this.from.button, this.to, this.until.node, this.until.button);
    this.times.append(line, this.hours);
    this.kinds.append(...this.five.map((x) => x.node), this.fiveSaid, this.lab, this.strip);
    this.node.append(this.kinds, this.said, this.times);
    this.kinds.hidden = this.times.hidden = true;
  }

  /** Still until it is known that it can be had here, so that it never opens and then shuts. */
  get still(): boolean {
    return !this.known || this.state === "none";
  }

  /** What the browser can do and what the page's config says. Neither asks anything of the player. */
  async ready(): Promise<void> {
    const state = rowState(await this.deps.config(), this.deps.cap());
    if (state === "hidden" || state === "unavailable" || state === "none") this.state = "none";
    this.known = true;
    this.changedRow();
  }

  private get shown(): On {
    return Object.assign({}, this.has, ...this.waiting) as On;
  }

  get summary(): string {
    if (this.state === null) return "";
    if (this.state === "none") return this.word("not_here");
    return this.word(some(this.shown) ? "turn_on" : "turn_off");
  }

  async open(): Promise<void> {
    const cfg = await this.deps.config();
    const state = rowState(cfg, this.deps.cap());
    this.state = state === "ok" ? "ok" : state === "denied" ? "denied" : state === "ios-install" ? "install" : "none";
    if (state === "ok" && cfg) {
      this.key = cfg.public_key;
      this.lengths = cfg.after_hours;
      await this.sync();
    }
    this.draw();
    this.changedRow();
  }

  private async sync(): Promise<void> {
    const held = await this.deps.current().catch(() => null);
    const stored = held ? await this.deps.api.put(held.keys, this.deps.zone(), null).catch(() => undefined) : null;
    if (held && stored === null) await held.sub.unsubscribe().catch(() => false);
    this.on = held && stored ? held : null;
    this.unread = stored === undefined;
    this.has = this.on ? stored! : NONE;
    if (this.on) this.asKept();
  }

  /** The hours as the server has them. */
  private asKept(): void {
    const { send_from_hour: from, send_until_hour: until } = this.has;
    this.anyTime = from === until;
    if (!this.anyTime) this.hour = { from, until };
  }

  draw(): void {
    const ok = this.state === "ok";
    this.kinds.hidden = !ok;
    this.times.hidden = !ok || !some(this.shown);
    this.said.hidden = ok && !this.failed;
    setText(this.said, this.state === "denied" ? this.word("reminders_denied") : this.state === "install" ? this.word("reminders_install") : this.failed ? this.word("reminders_failed") : "");
    if (!ok) return;
    const shown = this.shown;
    for (const { draw } of this.five) draw(shown);
    setText(this.fiveSaid, this.word("reminders_five_said"));
    setText(this.lab, this.word("reminders_away"));
    this.strip.setAttribute("aria-label", this.word("reminders_away"));
    this.strip.setAttribute("role", "group");
    const choices: (number | null)[] = [null, ...this.lengths];
    this.cells = keyed(this.strip, choices, String, this.cells, (h) => ({ node: button("sm-unit", () => this.press({ after_hours: h })) }));
    for (const h of choices) {
      const cell = this.cells.get(String(h))!.node;
      const key = h === null ? null : awayKey(h);
      setText(cell, key === null ? this.word("turn_off") : this.word(key.key.replace("ui.reminders.", "reminders_") as WordId, { n: String(key.n) }));
      cell.setAttribute("aria-pressed", String(h === shown.after_hours));
    }
    setText(this.timesLab, this.word("heading/reminders_window"));
    setText(this.any, this.word("reminders_any_time"));
    setText(this.set, this.word("reminders_set_hours"));
    this.any.setAttribute("aria-pressed", String(this.anyTime));
    this.set.setAttribute("aria-pressed", String(!this.anyTime));
    this.hours.hidden = this.anyTime;
    const hours = HOURS.map((h) => ({ id: String(h), text: hourName(h) }));
    this.from.draw(this.word("reminders_from"), hours, String(this.hour.from));
    this.until.draw(this.word("reminders_until"), hours, String(this.hour.until));
    setText(this.to, this.word("reminders_to"));
  }

  private window(anyTime: boolean): void {
    this.anyTime = anyTime;
    this.changed();
  }

  private line(kind: (typeof FIVE)[number][0], name: WordId): { node: HTMLElement; draw(shown: On): void } {
    const node = el("div", "sm-line"), label = el("p", "sm-lab"), strip = el("div", "sm-two");
    const on = button("sm-unit", () => this.press({ [kind]: true })), off = button("sm-unit", () => this.press({ [kind]: false }));
    strip.setAttribute("role", "group");
    strip.append(on, off);
    node.append(label, strip);
    return {
      node,
      draw: (shown) => {
        setText(label, this.word(name));
        strip.setAttribute("aria-label", this.word(name));
        setText(on, this.word("turn_on"));
        setText(off, this.word("turn_off"));
        on.setAttribute("aria-pressed", String(Boolean(shown[kind])));
        off.setAttribute("aria-pressed", String(!shown[kind]));
      },
    };
  }

  private changed(): void {
    this.press({});
  }

  private press(change: Partial<On>): void {
    this.waiting.push(change);
    this.draw();
    this.changedRow();
    this.last = this.last.then(() => this.keep(change)).then((kept) => {
      this.waiting.shift();
      this.failed = !kept;
      if (!kept && !this.waiting.length) this.asKept();
      this.draw();
      this.changedRow();
    });
  }

  /** What is on with `change`: subscribed first when nothing was, and unsubscribed when nothing is. False when it didn't go
   * through. */
  private async keep(change: Partial<On>): Promise<boolean> {
    if (this.unread) await this.sync();
    if (this.unread) return false;
    const has = { ...this.has, ...change };
    if (!some(has)) return this.on ? this.turnOff(this.on) : true;
    const got = this.on ?? await this.deps.subscribe(this.key);
    if (!got) {
      if (this.deps.cap() !== "denied") return false;
      await this.open();   // says so in place of the kinds
      return true;
    }
    // the kinds that are on and the one pressed, so that a pod of the build before refuses only a kind it doesn't have
    const kinds = Object.fromEntries(FIVE.filter(([kind]) => has[kind] || kind in change).map(([kind]) => [kind, has[kind]]));
    const choice: Choice = { after_hours: has.after_hours, send_from_hour: this.hour.from, send_until_hour: this.anyTime ? this.hour.from : this.hour.until, ...kinds };
    try {
      this.has = (await this.deps.api.put(got.keys, this.deps.zone(), choice))!;
      this.on = got;
    } catch {
      return false;
    }
    return true;
  }

  private async turnOff(was: Held): Promise<boolean> {
    try {
      await this.deps.api.off(was.keys.endpoint);
    } catch {
      return false;
    }
    await was.sub.unsubscribe().catch(() => false);
    this.on = null;
    this.has = NONE;
    return true;
  }
}
