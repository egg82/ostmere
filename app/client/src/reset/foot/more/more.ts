// The settings (SC79): every choice about the page in one place. Where the page has no rail it is the last button of the tabs, which
// opens a sheet of rows over them and closes it again. On a wide page the rail's foot has Settings, which opens the same rows beside
// itself without Feedback, and Feedback and Sound. Rows open in place, one at a time, all shut when the settings open. One for the
// page: the sheet is outside the screens, so a redraw, or a screen made again, leaves what is open and what was typed as they were.
import { browserSoundSwitch } from "../../../audio/mute";
import { noteSetting } from "../../../telemetry";
import { Layer } from "../../../ui/back";
import { el, setText } from "../../../ui/dom";
import { RAIL } from "../../../ui/layout";
import { devicePart } from "../device/part";
import type { AccountServer } from "../device/account";
import type { ScreenContext } from "../../shell/screen";
import type { Server } from "../../shell/server";
import type { WordId } from "../../shell/words";
import { CreditsPart } from "./credits";
import { FeedbackPart } from "./feedback";
import { holdUnder, letGo } from "./hold";
import { NotifyPart } from "./notify";
import { ReadingPart } from "./reading";
import { button, row, type Row } from "./row";
import { SoundLevels } from "./sound";

type Id = "feedback" | "reading" | "notify" | "device" | "credits";
const NAMES: Readonly<Record<Id, WordId>> = { feedback: "feedback_open", reading: "heading/reading", notify: "heading/reminders_heading", device: "devices_open", credits: "heading/credits" };
const IDS = Object.keys(NAMES) as Id[];
/** Less than this off the window's height is the address bar, not a keyboard. */
const KEYBOARD_PX = 150;

export class More {
  /** The last of the tabs, and the three at the rail's foot. */
  readonly tab = button("tab sm-more", () => this.toggle());
  readonly foot = el("div", "foot");
  private readonly tabWord = el("span", "tab-word");
  private readonly shade = el("div", "sm-shade");
  private readonly panel = el("div", "sm-sheet");
  private readonly title = el("div", "sm-title");
  private readonly heading = el("h2");
  private readonly shut = button("sm-x", () => this.close());
  private readonly soundRow = el("div", "sm-soundrow");
  private readonly levels: SoundLevels;
  private readonly on = button("sm-unit", () => this.sound(true));
  private readonly off = button("sm-unit", () => this.sound(false));
  private readonly soundCell = button("sm-cell sm-sound", () => this.sound(!this.mute.get()));
  private readonly settingsCell = button("sm-cell", () => this.beside(true));
  private readonly feedbackCell = button("sm-cell", () => this.beside(false));
  private readonly rows: Record<Id, Row>;
  private readonly feedback: FeedbackPart;
  private readonly reading: ReadingPart;
  private readonly notify: NotifyPart;
  private readonly device: ReturnType<typeof devicePart>;
  private readonly credits: CreditsPart;
  private readonly layer = new Layer(() => this.close());
  private readonly mute = browserSoundSwitch();
  /** The sheet or a popup is up, whether it holds the settings' rows, and the one row that is open. */
  private up = false;
  private menu = false;
  private at: Id | "sound" | null = null;
  /** Drawn once, so there are words to draw with. */
  private drawn = false;

  constructor(private readonly word: ScreenContext["word"], server: Pick<Server, "feedback" | "credits">, account: AccountServer) {
    this.feedback = new FeedbackPart((text) => server.feedback(text), word, () => this.draw());
    this.reading = new ReadingPart(word, (under, change) => holdUnder(this.panel, under, () => { change(); this.draw(); this.place(); }));
    this.notify = new NotifyPart(word, () => { if (this.drawn) this.draw(); });
    this.device = devicePart(account, word);
    this.credits = new CreditsPart(() => server.credits(), word, () => this.draw());
    this.levels = new SoundLevels(word, () => this.turn(this.at === "sound" ? null : "sound"));
    this.rows = Object.fromEntries(IDS.map((id) => [id, row(`sm-${id}-row`, () => this.turn(this.at === id ? null : id))])) as Record<Id, Row>;
    for (const id of IDS) this.rows[id].body.append(this[id].node);
    this.tab.dataset["part"] = this.settingsCell.dataset["part"] = "settings";   // what a note names it by (talk/things.ts)
    this.tab.append(this.tabWord);
    this.foot.append(this.settingsCell, this.feedbackCell, this.soundCell);
    const both = el("div", "sm-two"), mark = el("span", "sm-mark");
    mark.setAttribute("aria-hidden", "true");
    both.setAttribute("role", "group");
    both.append(this.on, this.off);
    this.soundRow.append(mark, this.levels.name, both, this.levels.node);
    this.title.append(this.heading, this.shut);
    this.shut.textContent = "\u00d7";
    this.panel.setAttribute("role", "dialog");
    this.panel.tabIndex = -1;
    this.shade.addEventListener("click", () => this.close());
    this.panel.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); this.close(); } });
    // a button that goes dead while it is asked about drops the focus, and Escape with it
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && document.activeElement === document.body) this.close(); });
    window.matchMedia(RAIL).addEventListener("change", () => this.close());
    window.visualViewport?.addEventListener("resize", () => this.keys());
    window.visualViewport?.addEventListener("scroll", () => this.keys());
    void this.notify.ready();
  }

  draw(): void {
    this.drawn = true;
    const sheetUp = this.up && !this.wide();
    setText(this.tabWord, this.word(sheetUp ? "close" : "settings"));
    this.tab.setAttribute("aria-expanded", String(sheetUp));
    const draft = this.feedback.draft ? this.word("unsent") : "";
    for (const id of IDS) {
      this.rows[id].draw(this.word(NAMES[id]), id === "feedback" ? draft : id === "notify" ? this.notify.summary : "");
      this.rows[id].set(this.at === id);
      this.rows[id].head.disabled = id === "notify" && this.notify.still;
    }
    this.drawCell(this.settingsCell, this.word("settings"), "", this.up && this.menu);
    this.drawCell(this.feedbackCell, this.word(NAMES.feedback), draft, this.up && !this.menu);
    this.drawSound();
    if (!this.up) return;
    if (this.at === "feedback") this.feedback.draw();
    if (this.at === "reading") this.reading.draw();
    if (this.at === "notify") this.notify.draw();
    if (this.at === "credits") this.credits.draw();
    const title = this.word(this.menu ? "settings" : NAMES.feedback);
    setText(this.heading, title);
    this.shut.setAttribute("aria-label", this.word("close"));
    this.panel.setAttribute("aria-label", title);
  }

  private drawCell(cell: HTMLButtonElement, name: string, state: string, open: boolean): void {
    let small = cell.querySelector("small");
    if (cell.firstChild === null) cell.append(el("span"), small = el("small"));
    setText(cell.firstChild as HTMLElement, name);
    setText(small!, state);
    small!.hidden = state === "" || state === this.word("turn_on") || state === this.word("turn_off");
    cell.classList.toggle("two", !small!.hidden);
    cell.setAttribute("aria-expanded", String(open));
  }

  private drawSound(): void {
    const on = this.mute.get();
    this.levels.draw(this.at === "sound");
    this.soundRow.classList.toggle("open", this.at === "sound");
    setText(this.soundCell, this.word(on ? "sound" : "sound_muted"));
    this.soundCell.setAttribute("aria-label", this.word(on ? "sound_on" : "sound_off"));
    this.soundCell.setAttribute("aria-pressed", String(on));
    this.soundCell.classList.toggle("off", !on);
    this.soundRow.classList.toggle("off", !on);
    setText(this.on, this.word("turn_on"));
    setText(this.off, this.word("turn_off"));
    this.on.setAttribute("aria-pressed", String(on));
    this.off.setAttribute("aria-pressed", String(!on));
  }

  /** The press is what sound/sound.ts hears the change by. */
  private sound(on: boolean): void {
    if (on !== this.mute.get()) noteSetting("sound", on ? "on" : "off");
    this.mute.set(on);
    this.drawSound();
  }

  private wide(): boolean {
    return window.matchMedia(RAIL).matches;
  }

  private toggle(): void {
    if (this.up) return this.close();
    this.menu = true;
    this.panel.className = "sm-sheet";
    this.panel.replaceChildren(...IDS.map((id) => this.rows[id].node), this.soundRow);
    this.show();
    this.panel.focus();
  }

  /** A button of the rail's foot: its popup, or closed if that is the one up. */
  private beside(menu: boolean): void {
    const same = this.up && this.menu === menu;
    if (this.up) this.close();
    if (same) return;
    this.menu = menu;
    this.panel.className = "sm-sheet sm-pop";
    this.panel.replaceChildren(this.title, ...(menu ? [...IDS.filter((id) => id !== "feedback").map((id) => this.rows[id].node), this.soundRow] : [this.rows.feedback.body]));
    this.show();
    if (menu) this.panel.focus();
    else this.turn("feedback");
  }

  private show(): void {
    this.up = true;
    document.body.append(this.shade, this.panel);
    letGo(this.panel);
    this.place();
    this.layer.set(true);
    this.draw();
  }

  /** The sheet stands on the tabs, as tall as they are now. */
  private place(): void {
    // the tabs are at the foot on a phone and at the top on a tablet held upright
    const bar = this.tab.parentElement?.getBoundingClientRect();
    const tall = bar && bar.bottom >= window.innerHeight - 1 ? window.innerHeight - bar.top : 0;
    for (const node of [this.shade, this.panel]) node.style.setProperty("--bar-h", `${tall}px`);
  }

  private turn(id: Id | "sound" | null): void {
    if (this.at === "device") this.device.close();
    if (this.at !== id) letGo(this.panel);
    this.at = id;
    if (id === "device") this.device.open();
    if (id === "notify") void this.notify.open();
    if (id === "credits") void this.credits.open();
    // the popup has its one body alone, which the row has hidden while it was shut
    this.draw();
    // Sound is the last row, and opens downwards
    if (id === "sound") this.panel.scrollTop = this.panel.scrollHeight;
    if (id === "feedback") this.feedback.field.focus();
    this.keys();
  }

  close(): void {
    if (!this.up) return;
    const from = !this.wide() ? this.tab : this.menu ? this.settingsCell : this.feedbackCell;
    const inside = this.panel.contains(document.activeElement);
    if (this.at === "device") this.device.close();
    if (!this.menu) this.rows.feedback.node.append(this.rows.feedback.body);
    this.up = false;
    this.at = null;
    this.panel.dispatchEvent(new Event("close"));   // as a dialog says it: what waits for the page comes back (talk/notes.ts)
    this.panel.remove();
    this.shade.remove();
    this.layer.set(false);
    this.draw();
    if (inside) from.focus();
  }

  /** The phone's keyboard is up: the sheet stands on it and holds the box and Send alone. */
  private keys(): void {
    const view = window.visualViewport;
    const tall = view ? window.innerHeight - view.height - view.offsetTop : 0;
    const up = this.up && !this.wide() && this.at === "feedback" && tall > KEYBOARD_PX;
    this.panel.classList.toggle("keys", up);
    this.panel.style.setProperty("--keys", `${up ? tall : 0}px`);
  }
}
