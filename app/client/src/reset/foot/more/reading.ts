// The Reading row of the settings: the text's size (SC70), the journal's letters and motion (SC68), each kept on this device
// (prefs/) and working as it is pressed.
import { choose, chosen, type Chosen, type Setting } from "../../../prefs/choices";
import { apply, deviceStill, onDevice } from "../../../prefs/page";
import { noteSetting } from "../../../telemetry";
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { WordId } from "../../shell/words";
import { button } from "./row";

interface Line<K extends Setting> {
  setting: K;
  name: WordId;
  units: readonly (readonly [NonNullable<Chosen[K]>, WordId])[];
  /** What holds while the player hasn't picked. */
  now(): NonNullable<Chosen[K]>;
}

const LINES: readonly [Line<"size">, Line<"journal">, Line<"motion">] = [
  { setting: "size", name: "text_size", units: [[1, "size_normal"], [1.2, "size_large"], [1.4, "size_larger"]], now: () => 1 },
  { setting: "journal", name: "journal", units: [["hand", "by_hand"], ["plain", "by_type"]], now: () => "hand" },
  { setting: "motion", name: "motion", units: [["on", "turn_on"], ["off", "turn_off"]], now: () => (deviceStill() ? "off" : "on") },
];

export class ReadingPart {
  readonly node = el("div", "sm-reading");
  private readonly draws: (() => void)[];

  /** `hold` makes a change with `under` staying where it is on screen. */
  constructor(private readonly word: ScreenContext["word"], private readonly hold: (under: HTMLElement, change: () => void) => void) {
    this.draws = LINES.map((line) => this.line(line as Line<Setting>));
    onDevice(() => this.draw());   // Motion, unpicked, is the device's: an open row says so too
  }

  draw(): void {
    for (const draw of this.draws) draw();
  }

  private line({ setting, name, units, now }: Line<Setting>): () => void {
    const node = el("div", `sm-line sm-${setting}`), label = el("p", "sm-lab"), strip = el("div", "sm-two");
    const buttons = units.map(([value]) => {
      const unit: HTMLButtonElement = button(value === "hand" ? "sm-unit sm-hand" : "sm-unit", () => this.hold(unit, () => { if (value !== (chosen()[setting] ?? now())) noteSetting(setting, value); choose(setting, value); apply(); this.draw(); }));
      return unit;
    });
    strip.setAttribute("role", "group");
    strip.append(...buttons);
    node.append(label, strip);
    this.node.append(node);
    return () => {
      const picked = chosen()[setting] ?? now();
      setText(label, this.word(name));
      strip.setAttribute("aria-label", this.word(name));
      units.forEach(([value, says], i) => {
        setText(buttons[i]!, this.word(says));
        buttons[i]!.setAttribute("aria-pressed", String(value === picked));
      });
    };
  }
}
