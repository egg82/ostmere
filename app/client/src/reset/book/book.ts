// The Book's tab (SC51, SC52, SC73): the front with its parts, or one page over it, which back closes. The tab's mark leads
// straight to the first new page.
import { scrollPage, scrolled } from "../shell/scroll";
import { el } from "../../ui/dom";
import { Layer } from "../../ui/back";
import type { Tab, TabContext } from "../shell/home";
import type { View } from "../shell/screen";
import { front, type Front } from "./front";
import { keptOf, type Kept } from "./kept";
import { lost } from "./lost";
import { over, type Over } from "./over";

class BookTab implements Tab {
  readonly node = el("div", "book-screen");
  private view: View | null = null;
  private readonly kept: Kept;
  private readonly layer = new Layer(() => { this.close(); });
  private readonly front: Front;
  private readonly over: Over;
  private readonly lost: ReturnType<typeof lost>;
  /** Today's page, to be shown at its end once its lines are on it. */
  private toEnd: string | null = null;

  constructor(private readonly ctx: TabContext) {
    const kept = this.kept = keptOf(ctx.actions);
    this.front = front(ctx, kept, { part: (part) => { kept.part = part; this.render(); ctx.recount(); }, open: (page) => { this.open(page); } });
    this.over = over(ctx, kept, () => { this.close(); }, () => { if (this.view && kept.page !== null) this.open(kept.next(this.view, kept.page)); });
    this.lost = lost(ctx, () => {
      const day = kept.page !== null && kept.daysLost.has(kept.page) ? kept.page : null;
      kept.lost = false;
      if (day !== null) this.askDay(day);
      if (this.view) this.draw(this.view);
    });
    this.node.append(this.lost.node, this.front.node, this.over.node);
  }

  draw(view: View): void {
    this.view = view;
    const out = this.kept.fetch(view);
    void out?.then(() => { if (this.view === view && this.node.isConnected) this.arrived(view); });
    this.render();
    if (!out && this.kept.toToday) this.showToday();
    else this.freshen();
  }

  /** The tab was tapped: to the first new page, and with none, out of the one that is open. */
  tapped(): void {
    if (!this.view) return;
    this.kept.home = null;
    const first = this.kept.unread(this.view)[0];
    if (first === undefined) this.close();
    else if (this.kept.find(first)) this.open(first);
    else this.kept.wantsFirst = true;
  }

  where(): string {
    return this.kept.page === null ? "book" : `book/${this.kept.page}`;
  }

  left(): void {
    this.kept.home = null;
    this.layer.set(false);
  }

  /** The words came, or didn't: what was waiting for them goes on. */
  private arrived(view: View): void {
    if (this.kept.wantsFirst && !this.kept.lost) {
      this.kept.wantsFirst = false;
      this.open(this.kept.unread(view)[0] ?? null);
    }
    this.render();
    if (this.kept.toToday && !this.kept.lost) this.showToday();
    this.ctx.recount();
  }

  private showToday(): void {
    this.kept.toToday = false;
    const page = this.kept.today();
    if (page !== null) { this.open(page); return; }
    // nothing has been said: the part, which says so
    this.kept.home = null;
    this.kept.page = null;
    this.kept.part = "happened";
    this.render();
  }

  private askDay(page: string): void {
    void this.kept.fetchDay(page).then(() => {
      if (this.kept.page !== page || !this.node.isConnected) return;
      this.render();
      if (this.kept.daysLost.has(page)) { this.lost.node.scrollIntoView({ block: "nearest" }); return; }
      this.atEnd();
      this.toEnd = null;   // once: a line that comes later doesn't move the page
    });
  }

  /** A line can come while today's page is up: it is asked for again with each view, and the new line stands at its end. The page
   * doesn't move by itself. A day that got no answer waits to be told to try again. */
  private freshen(): void {
    const page = this.kept.page;
    if (page === null || this.kept.daysLost.has(page)) return;
    if (this.kept.find(page)?.chapter.part !== "happened") return;
    if (page === this.kept.today() || !this.kept.days.has(page)) this.askDay(page);
  }

  private atEnd(): void {
    if (this.toEnd === null || this.toEnd !== this.kept.page || !this.kept.days.has(this.toEnd)) return;
    this.over.node.scrollIntoView({ block: "end" });
  }

  private open(page: string | null): void {
    const found = page === null ? null : this.kept.find(page);
    if (!found) return;
    if (this.kept.page === null) this.kept.listAt = scrolled();
    if (this.kept.part !== found.chapter.part) this.kept.listAt = 0;
    this.kept.part = found.chapter.part;
    this.kept.page = found.page.page;
    this.render();
    this.over.node.scrollIntoView({ block: "start" });   // the home screen's newest question and the rest stand above it
    this.node.querySelector<HTMLElement>(".leaf-title")?.focus({ preventScroll: true });
    this.toEnd = found.page.page === this.kept.today() ? found.page.page : null;
    if (found.chapter.part === "happened") this.askDay(found.page.page);
    this.atEnd();
    this.ctx.recount();
  }

  private close(): void {
    const closed = this.kept.page;
    if (closed === null) return;
    const inHand = document.activeElement === document.body || this.node.contains(document.activeElement);
    const home = this.kept.home;
    this.kept.home = null;
    this.kept.page = null;
    this.layer.set(false);
    this.render();
    if (home) { home(); return; }
    scrollPage(this.kept.listAt);
    // The keyboard goes back to the page's row, or to the part where the list has none for it.
    const to = (name: string): HTMLElement | null => this.node.querySelector<HTMLElement>(name);
    if (inHand) (to(`.book-row[data-page="${closed}"]`) ?? to(".book-part[aria-pressed=\"true\"]"))?.focus({ preventScroll: true });
    this.ctx.recount();
  }

  private render(): void {
    const view = this.view;
    if (!view) return;
    this.lost.show(this.kept.lost || (this.kept.page !== null && this.kept.daysLost.has(this.kept.page)));
    const up = this.over.draw(view);
    this.layer.set(up);
    this.over.node.hidden = !up;
    this.front.node.hidden = up;
    if (!up) this.front.draw(view);
  }
}

export function bookTab(ctx: TabContext): Tab {
  return new BookTab(ctx);
}
