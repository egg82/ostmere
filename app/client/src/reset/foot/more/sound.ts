// What Sound's row of the settings opens to (SC65, SC62, SC79): a level for Music, one for Ambience and one for Buttons,
// and how often music comes. Each is kept on this device (prefs/) and works as it moves; sound/sound.ts hears a level by its input.
import { choose, chosen, type Chosen } from "../../../prefs/choices";
import { noteSetting } from "../../../telemetry";
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { WordId } from "../../shell/words";
import { levelOf, type LevelKind } from "../../sound/levels";
import { button } from "./row";

const LEVELS: readonly (readonly [LevelKind, WordId])[] = [["music", "level_music"], ["ambience", "level_ambience"], ["buttons", "level_buttons"]];
const PLAYS: readonly (readonly [NonNullable<Chosen["plays"]>, WordId])[] = [["seldom", "music_seldom"], ["sometimes", "music_sometimes"], ["often", "music_often"]];

export class SoundLevels {
  /** The row's name, which opens it, and what it opens to. */
  readonly name: HTMLButtonElement;
  readonly node = el("div", "sm-levels");
  private readonly says = el("span");
  private readonly draws: (() => void)[];

  constructor(private readonly word: ScreenContext["word"], press: () => void) {
    this.name = button("sm-head sm-sname", press);
    const chevron = el("span", "sm-chev");
    chevron.setAttribute("aria-hidden", "true");
    this.name.append(this.says, chevron);
    this.node.hidden = true;
    this.draws = [...LEVELS.map(([kind, name]) => this.level(kind, name)), this.plays()];
  }

  draw(open: boolean): void {
    setText(this.says, this.word("sound"));
    this.name.setAttribute("aria-expanded", String(open));
    this.node.hidden = !open;
    if (open) for (const draw of this.draws) draw();
  }

  private level(kind: LevelKind, name: WordId): () => void {
    const line = el("label", "sm-level"), label = el("span", "sm-lab"), input = el("input"), much = el("span", "sm-much");
    input.type = "range";
    input.min = "0";
    input.max = "100";
    input.step = "5";
    input.dataset["level"] = kind;
    much.setAttribute("aria-hidden", "true");
    line.append(label, input, much);
    this.node.append(line);
    const draw = (): void => {
      const level = levelOf(kind);
      const says = level === 0 ? this.word("turn_off") : this.word("level_now", { n: String(level) });
      setText(label, this.word(name));
      setText(much, says);
      if (input.value !== String(level)) input.value = String(level);
      input.style.setProperty("--v", `${level}%`);
      input.setAttribute("aria-label", this.word(name));
      input.setAttribute("aria-valuetext", says);
    };
    // where a drag began: it is reported once, as it is let go
    let from: number | undefined;
    input.addEventListener("input", () => { from ??= levelOf(kind); choose(kind, Number(input.value)); draw(); });
    input.addEventListener("change", () => {
      if (from !== undefined && levelOf(kind) !== from) noteSetting(kind, levelOf(kind));
      from = undefined;
    });
    return draw;
  }

  private plays(): () => void {
    const line = el("div", "sm-line sm-plays"), label = el("p", "sm-lab"), strip = el("div", "sm-two");
    const draw = (): void => {
      const picked = chosen().plays ?? "sometimes";
      setText(label, this.word("music_plays"));
      strip.setAttribute("aria-label", this.word("music_plays"));
      PLAYS.forEach(([value, says], i) => {
        setText(buttons[i]!, this.word(says));
        buttons[i]!.setAttribute("aria-pressed", String(value === picked));
      });
    };
    const buttons = PLAYS.map(([value]) => button("sm-unit", () => {
      if (value !== (chosen().plays ?? "sometimes")) noteSetting("plays", value);
      choose("plays", value);
      draw();
    }));
    strip.setAttribute("role", "group");
    strip.append(...buttons);
    line.append(label, strip);
    this.node.append(line);
    return draw;
  }
}
