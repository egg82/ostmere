// The camp's level on the head: the level, the bar to the next and what the next brings, as View.camp words them. The page only
// draws the bar from the store's motion. Held, the store at `held_at`, the bar is full and marked, and `held_says` is said instead.
// A level reached since the bar was last on screen bursts on it, the first level too, as on today's page (ui/feedback/ladder.ts).
import { el, pulse, setText } from "../../ui/dom";
import { heldAt } from "../shell/amounts";
import type { View } from "../shell/screen";

export class CampBar {
  readonly node = el("div", "camp-bar");
  private readonly title = el("span", "camp-title");
  private readonly said = el("span", "camp-said");
  private readonly track = el("span", "camp-track");
  private readonly fill = el("span", "camp-fill");
  /** Where the level last on screen starts: -1 before the first level, null before anything was drawn. */
  private from: number | null = null;

  constructor() {
    const head = el("span", "camp-head");
    head.append(this.title, this.said);
    this.track.append(this.fill);
    this.track.setAttribute("aria-hidden", "true");
    this.node.append(head, this.track);
    this.node.hidden = true;
  }

  /** `whole`: a scene has the goal alone. */
  draw(view: View, whole: boolean, now: number): void {
    const camp = view.camp;
    this.node.hidden = !whole || camp === null;
    if (!whole) return;
    const { from } = this;
    this.from = camp?.level_from ?? -1;
    if (!camp) return;
    if (from !== null && camp.level_from > from) pulse(this.node, "burst");
    const there = heldAt(camp.now, now), to = camp.level_to;
    const held = camp.held_at !== null && there >= camp.held_at;
    const done = to === null || held ? 1 : Math.min(1, Math.max(0, (there - camp.level_from) / (to - camp.level_from)));
    setText(this.title, camp.title);
    setText(this.said, (held ? camp.held_says : camp.next) ?? "");
    this.track.classList.toggle("camp-held", held);
    this.fill.style.transform = `scaleX(${done})`;
  }
}
