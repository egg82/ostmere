// Notifications for this device (SC79): the one kind that works, its length or Off in one strip, and the hours, which are every
// kind's. What a device has on of the other two, from the old game, is sent back as it is stored. Whether this browser and this copy
// can have it at all is read as the page starts; nothing is asked of the server or the player until the row is opened, and each time.
import { httpReminders, type Reminder } from "../../../api/reminders";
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

type Held = { sub: PushSubscription; keys: Subscribed };

const clock = new Intl.DateTimeFormat("en", { hour: "numeric" });
const hourName = (h: number): string => clock.format(new Date(2000, 0, 1, h));

export class NotifyPart {
  readonly node = el("div", "sm-notify");
  private readonly said = el("p", "sm-note");
  private readonly kinds = el("div", "sm-kinds");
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
  private away: number | null = null;
  private others = { hands_free: false, story: false };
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
    this.kinds.append(this.lab, this.strip);
    this.node.append(this.kinds, this.times, this.said);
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

  get summary(): string {
    if (this.state === null) return "";
    if (this.state === "none") return this.word("not_here");
    return this.word(this.some ? "turn_on" : "turn_off");
  }

  private get some(): boolean {
    return this.away !== null || (this.on !== null && (this.others.hands_free || this.others.story));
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
    this.away = this.on ? stored!.after_hours : null;
    this.others = { hands_free: Boolean(this.on && stored!.hands_free), story: Boolean(this.on && stored!.story) };
    if (!this.on) return;
    this.anyTime = stored!.send_from_hour === stored!.send_until_hour;
    if (!this.anyTime) this.hour = { from: stored!.send_from_hour, until: stored!.send_until_hour };
  }

  draw(): void {
    const ok = this.state === "ok";
    this.kinds.hidden = !ok;
    this.times.hidden = !ok || !this.some;
    this.said.hidden = ok && !this.failed;
    setText(this.said, this.state === "denied" ? this.word("reminders_denied") : this.state === "install" ? this.word("reminders_install") : this.failed ? this.word("reminders_failed") : "");
    if (!ok) return;
    setText(this.lab, this.word("reminders_away"));
    this.strip.setAttribute("aria-label", this.word("reminders_away"));
    this.strip.setAttribute("role", "group");
    const choices: (number | null)[] = [null, ...this.lengths];
    this.cells = keyed(this.strip, choices, String, this.cells, (h) => ({ node: button("sm-unit", () => void this.pick(h)) }));
    for (const h of choices) {
      const cell = this.cells.get(String(h))!.node;
      const key = h === null ? null : awayKey(h);
      setText(cell, key === null ? this.word("turn_off") : this.word(key.key.replace("ui.reminders.", "reminders_") as WordId, { n: String(key.n) }));
      cell.setAttribute("aria-pressed", String(h === this.away));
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

  private choice(away: number | null): Reminder {
    return { after_hours: away, send_from_hour: this.hour.from, send_until_hour: this.anyTime ? this.hour.from : this.hour.until, ...this.others };
  }

  private changed(): void {
    this.draw();
    if (this.on) void this.put(this.on, this.away);
  }

  /** A length, or Off: subscribed first when nothing was on, and unsubscribed when nothing is. */
  private async pick(away: number | null): Promise<void> {
    if (away === this.away) return;
    if (away === null && !this.others.hands_free && !this.others.story) return this.turnOff();
    const got = this.on ?? await this.deps.subscribe(this.key);
    if (!got) {
      if (this.deps.cap() === "denied") await this.open();
      return;
    }
    await this.put(got, away);
  }

  private async put(on: Held, away: number | null): Promise<void> {
    try {
      await this.deps.api.put(on.keys, this.deps.zone(), this.choice(away));
      this.on = on;
      this.away = away;
      this.failed = false;
    } catch {
      this.failed = true;
    }
    this.draw();
    this.changedRow();
  }

  private async turnOff(): Promise<void> {
    const was = this.on;
    if (was) {
      try {
        await this.deps.api.off(was.keys.endpoint);
      } catch {
        this.failed = true;
        this.draw();
        return;
      }
      await was.sub.unsubscribe().catch(() => false);
    }
    this.on = this.away = null;
    this.failed = false;
    this.draw();
    this.changedRow();
  }
}
