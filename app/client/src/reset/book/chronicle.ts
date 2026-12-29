// The chronicle (SC52): one running page with a heading for each day, each line said that day and what brought it. It opens at
// its end, or at a day that a link led to; the days before and after come as the reader nears them, and what is on screen stays where it is.
import { el, setText } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import type { ScreenContext, View } from "../shell/screen";
import type { BookPage, Kept } from "./kept";
import { leafKey, written } from "./leaf";

type DayLine = Wire["DayLine"];

function said(ctx: ScreenContext, view: View, line: DayLine): HTMLElement {
  const node = el("div", line.voice === "telling" ? "chron-line story" : "chron-line");
  node.append(written(ctx, view, line, "chron-text"));
  if (line.brought_by !== null) node.append(el("p", "chron-cause", line.brought_by.words));
  return node;
}

class Day {
  readonly node = el("li", "chron-stretch");
  private readonly body = el("div", "v-body");
  private drawn = "";

  constructor(private readonly ctx: ScreenContext, page: BookPage) {
    this.node.dataset["page"] = page.page;
    this.node.append(el("h2", "v-title", page.title), this.body);
  }

  draw(view: View, lines: readonly DayLine[], newest: boolean): void {
    this.node.classList.toggle("bf-newest", newest);
    const key = leafKey(view, { lines: [...lines] });
    if (key === this.drawn) return;
    this.drawn = key;
    this.body.replaceChildren(...lines.map((l) => said(this.ctx, view, l)));
  }
}

export class Chronicle {
  readonly node = el("div", "book-chronicle");
  private readonly box = el("div", "chron-all");
  private readonly list = el("ol", "chron-days");
  private readonly none = el("p", "book-empty");
  private readonly days = new Map<string, Day>();
  private view: View | null = null;
  /** An older day is on its way. */
  private asking = false;
  /** Where the chronicle last put itself: a scroll from anywhere else is the reader's. */
  private put = 0;

  /** `moved`: a day has come, or hasn't. */
  constructor(private readonly ctx: ScreenContext, private readonly kept: Kept, private readonly moved: () => void) {
    this.box.tabIndex = 0;   // the arrow keys scroll it
    this.box.setAttribute("role", "region");
    this.box.addEventListener("scroll", () => { this.scrolled(); });
    this.box.append(this.none, this.list);
    this.node.append(this.box);
  }

  /** Today can get a line at any time, so it is asked for with each view. */
  draw(view: View): void {
    this.view = view;
    setText(this.none, this.ctx.word("happened_empty"));
    this.show();
    for (const page of this.shown()) if (!this.kept.isWhole(page.page) && !this.kept.daysLost.has(page.page)) this.ask(page.page);
  }

  /** The days that got no answer, asked for again. */
  again(): void {
    for (const page of [...this.kept.daysLost]) this.ask(page);
  }

  /** The day in hand, or else the last whose heading has passed the top of the text. */
  marked(): string | null {
    if (this.kept.marked !== null) return this.kept.marked;
    const top = this.box.getBoundingClientRect().top + 24;
    const shown = [...this.list.children] as HTMLElement[];
    const past = shown.filter((day) => day.getBoundingClientRect().top <= top);
    return (past.at(-1) ?? shown[0])?.dataset["page"] ?? null;
  }

  focus(): void {
    this.box.focus({ preventScroll: true });
  }

  private pages(): BookPage[] {
    return this.kept.book?.chapters.find((c) => c.part === "happened")?.pages ?? [];
  }

  private shown(): BookPage[] {
    const pages = this.pages(), from = pages.findIndex((p) => p.page === this.kept.from), to = pages.findIndex((p) => p.page === this.kept.to);
    return from < 0 ? pages.slice(-1) : pages.slice(from, to < 0 ? undefined : to + 1);
  }

  private ask(page: string): void {
    void this.kept.fetchDay(page).then(() => {
      if (!this.node.isConnected) return;
      this.show();
      this.moved();
    });
  }

  private show(): void {
    const view = this.view;
    if (!view) return;
    const pages = this.shown(), { box, list, kept } = this;
    kept.from = pages[0]?.page ?? null;
    this.none.hidden = pages.length > 0;
    list.hidden = pages.length === 0;
    box.setAttribute("aria-label", kept.book?.chapters.find((c) => c.part === "happened")?.title ?? "");
    box.setAttribute("aria-busy", String(pages.some((p) => !kept.days.has(p.page) && !kept.daysLost.has(p.page))));
    const there = new Set(pages.map((p) => p.page));
    for (const [id, day] of this.days) if (!there.has(id)) day.node.remove();
    pages.forEach((page, at) => {
      let day = this.days.get(page.page);
      if (!day) this.days.set(page.page, (day = new Day(this.ctx, page)));
      day.draw(view, kept.days.get(page.page) ?? [], page.page === kept.today());
      if (list.children[at] !== day.node) list.insertBefore(day.node, list.children[at] ?? null);
    });
    this.place();
    this.fill();
  }

  /** Where the reader was, which a page that has been away has lost: at the end it stays there as lines come. */
  private place(): void {
    this.box.scrollTop = this.kept.at ?? this.box.scrollHeight;
    this.put = this.box.scrollTop;
  }

  private scrolled(): void {
    const { box, kept } = this;
    if (box.clientHeight === 0) return;   // put away, not scrolled
    if (Math.abs(box.scrollTop - this.put) > 2) kept.marked = null;
    this.put = box.scrollTop;
    kept.at = kept.to === null && box.scrollHeight - box.clientHeight - box.scrollTop < 4 ? null : box.scrollTop;
    this.fill();
    this.moved();
  }

  /** The day after the newest on the page and the day before the oldest, once less than a screen is left below or above. What is on the
   * page comes first, then what is below. */
  private fill(): void {
    const { box, kept } = this, newest = this.shown().at(-1)?.page;
    if (this.asking || newest === undefined || !kept.days.has(newest) || box.clientHeight === 0) return;
    if (kept.to !== null && box.scrollHeight - box.clientHeight - box.scrollTop < box.clientHeight) { this.onward(); return; }
    if (box.scrollTop >= box.clientHeight) return;
    const pages = this.pages(), older = pages[pages.findIndex((p) => p.page === kept.from) - 1]?.page;
    if (older === undefined || kept.daysLost.has(older)) return;
    this.asking = true;
    void kept.fetchDay(older).then(() => {
      this.asking = false;
      if (!this.node.isConnected) return;
      if (kept.days.has(older)) this.grow(older);
      this.moved();
    });
  }

  /** A day more at the foot, which moves nothing above it. */
  private onward(): void {
    const { kept } = this, pages = this.pages(), next = pages[pages.findIndex((p) => p.page === kept.to) + 1]?.page;
    if (next === undefined || kept.daysLost.has(next)) return;
    this.asking = true;
    void kept.fetchDay(next).then(() => {
      this.asking = false;
      if (!this.node.isConnected) return;
      if (kept.days.has(next) && kept.to !== null) {
        kept.to = next === kept.today() ? null : next;
        this.show();
      }
      this.moved();
    });
  }

  /** A day more at the top: the page is as much further down as it has grown. */
  private grow(older: string): void {
    const { box, kept } = this, tall = box.scrollHeight, at = box.scrollTop;
    kept.from = older;
    const page = this.shown()[0]!, day = new Day(this.ctx, page);
    this.days.set(older, day);
    day.draw(this.view!, kept.days.get(older) ?? [], false);
    this.list.insertBefore(day.node, this.list.children[0] ?? null);
    if (kept.at !== null) kept.at = at + box.scrollHeight - tall;
    this.place();
    this.fill();
  }
}
