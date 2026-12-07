// The wait line (contract/goals/goals.txt, "Goals"; decisions.md, "Progress is stated, never hinted"): when a story beat waits on the
// clock alone, or on a card's fights lost, one line of plain text at the top of the deck says so: "Something new" (or "Further on" for a clock a day or more off), the
// fights lost against the count a card's beat waits on, a hidden store's count the content says to state, the time left, and the store whose running dry stops the
// clock (or "not running" for a stopped one no dry store explains), whose line carries the story mark. It names no beat. Not a card and not a control: nothing to tap or focus.
// Gone while no story beat waits on either.
import type { Goal, View } from "../../api/types";
import { sample } from "../../game/page/clock";
import { storyMarks } from "../../game/story/story";
import { UI } from "../../game/page/text";
import { el, setText } from "../dom";
import type { PartContext } from "../part";

const DAY = 86400;   // game seconds; a clock this far off reads "further on", the count itself unchanged

export class WaitLine {
  readonly root = el("p", "wait-line");
  private at: number | null = null;
  private feed: string | null = null;
  private stopped = false;
  private fights: Goal[] = [];
  private count: Goal | null = null;

  constructor(private readonly ctx: PartContext) {
    this.root.hidden = true;
  }

  update(view: View): void {
    const { clock, fights } = storyMarks(this.ctx.catalog, view);
    this.root.hidden = clock === null && fights.length === 0;
    this.fights = fights;
    this.at = clock?.at ?? null;
    this.feed = clock?.feeds[0] ?? null;
    this.stopped = clock?.stopped ?? false;
    this.count = clock !== null && clock.store !== null && clock.value !== null ? clock : null;
  }

  tick(t: number): void {
    if (this.root.hidden) return;
    const { catalog } = this.ctx;
    const { text, format } = catalog;
    const far = this.at !== null && this.at - t >= DAY;
    const title = text.get(far ? UI.nextLater : UI.nextUnnamed);
    this.root.dataset["teach"] = far ? "wait-later" : "wait-new";
    const store = this.feed === null ? "" : catalog.storeLabel(this.feed);
    const left = this.at === null ? "" : text.fill(UI.goalIn, { d: format.duration(Math.max(0, this.at - t)) });
    const feed = this.feed !== null ? text.fill(this.stopped ? UI.goalPaused : UI.goalWhile, { store })
      : this.stopped ? text.get(UI.goalStopped) : "";
    const lost = this.fights.map((g) => text.fill(UI.goalLost, {
      card: catalog.cardLabel(g.card ?? ""), n: format.amount(g.value ? sample(g.value, t) : 0, g.target),
    }));
    const counted = this.count === null || this.count.value === null ? "" : text.fill(UI.goalCount, {
      store: catalog.storeLabel(this.count.store ?? ""), n: format.amount(sample(this.count.value, t), this.count.target),
    });
    setText(this.root, [title.charAt(0).toUpperCase() + title.slice(1), ...lost, counted, left, feed].filter((s) => s).join(" · "));
  }
}
