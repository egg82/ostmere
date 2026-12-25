// The Book's tab (SC51, SC52, SC73): the row of parts, and under it the chronicle, a part's list, or one page, which Back
// closes. The journal has no list: it is up at its newest page, or the first new one, and the arrows turn it. The tab leads
// to the first new page, and with none to the chronicle. The mark and every link open a page by showPage().
import { scrollPage, scrolled } from "../frame/scroll";
import { el } from "../../ui/dom";
import { Layer } from "../../ui/back";
import type { Tab, TabContext } from "../shell/home";
import type { View } from "../shell/screen";
import { Chronicle } from "./chronicle";
import { front } from "./front";
import { head } from "./head";
import { keptOf, type Kept, type Part } from "./kept";
import { lost } from "./lost";
import { over } from "./over";

class BookTab implements Tab {
  readonly node = el("div", "book-screen");
  private view: View | null = null;
  private readonly kept: Kept;
  private readonly layer = new Layer(() => { this.close(); });
  private readonly head: ReturnType<typeof head>;
  private readonly chronicle: Chronicle;
  private readonly front: ReturnType<typeof front>;
  private readonly over: ReturnType<typeof over>;
  private readonly lost: ReturnType<typeof lost>;

  constructor(private readonly ctx: TabContext) {
    const kept = this.kept = keptOf(ctx.actions);
    this.head = head(ctx, kept, (part) => { this.toPart(part); });
    this.chronicle = new Chronicle(ctx, kept, () => { this.sayLost(); });
    this.front = front(ctx, kept, (page) => { this.open(page); });
    this.over = over(ctx, kept, () => { this.close(); }, () => { if (this.view && kept.page !== null) this.open(kept.next(this.view, kept.page)); },
      (by) => { this.turn(by); }, () => { this.render(); this.ctx.recount(); },
      () => this.led());
    this.lost = lost(ctx, () => {
      const words = kept.lost;
      kept.lost = false;
      if (!words) this.chronicle.again();
      if (this.view) this.draw(this.view);
    });
    this.node.append(this.head.node, this.lost.node, this.chronicle.node, this.front.node, this.over.node);
    this.node.addEventListener("keydown", (e) => {
      const by = e.key === "ArrowLeft" ? -1 : e.key === "ArrowRight" ? 1 : null;
      if (by === null || e.altKey || e.ctrlKey || e.metaKey) return;   // Alt and an arrow is the browser's own Back
      if (this.turn(by)) e.preventDefault();
    });
  }

  draw(view: View): void {
    this.view = view;
    void this.kept.fetch(view)?.then(() => { if (this.view === view && this.node.isConnected) this.arrived(view); });
    this.render();
  }

  tapped(): void {
    if (!this.view) return;
    const first = this.kept.unread(this.view)[0];
    this.kept.goes = first === undefined;
    this.kept.wanted = null;
    if (first === undefined) this.toPart("happened");
    else this.showPage(first, false);
  }

  showPage(id: string, linked: boolean): void {
    if (this.kept.find(id)) this.open(id, linked);
    else this.kept.wanted = { id, linked };
  }

  where(): string {
    return this.kept.page === null ? "book" : `book/${this.kept.page}`;
  }

  left(): void {
    this.layer.set(false);
  }

  /** The words came, or didn't: what was waiting for them goes on. */
  private arrived(view: View): void {
    const wanted = this.kept.wanted;
    if (wanted && !this.kept.lost) {
      this.kept.wanted = null;
      this.open(wanted.id, wanted.linked);
    }
    this.render();
    this.ctx.recount();
  }

  private toPart(part: Part): void {
    if (part === "happened") this.kept.toNewest();
    this.kept.part = part;
    this.kept.page = null;
    this.kept.linked = null;
    this.render();
    this.ctx.recount();
  }

  /** The page that is up was come to by a link, and the way back to where that was is still there. */
  private led(): boolean {
    return this.kept.linked !== null && this.kept.linked === this.kept.page && this.ctx.trail.any;
  }

  private open(id: string | null, linked = false): void {
    const found = id === null ? null : this.kept.find(id);
    if (!found) return;
    if (found.chapter.part === "happened") {
      this.kept.toDay(found.page.page);
      this.render();
      this.ctx.recount();
      return;
    }
    if (this.kept.page === null) this.kept.listAt = scrolled();
    if (this.kept.part !== found.chapter.part) this.kept.listAt = 0;
    this.kept.part = found.chapter.part;
    this.kept.page = found.page.page;
    this.kept.linked = linked ? found.page.page : null;
    this.render();
    this.node.scrollIntoView({ block: "start" });   // the home screen's newest question and the rest stand above it
    this.node.querySelector<HTMLElement>(".leaf-title")?.focus();   // which brings it into view where large text has the parts fill the screen
    this.ctx.recount();
  }

  /** A page of the journal onward or back. The keyboard stays on the button or part it was on, while that is still there. */
  private turn(by: -1 | 1): boolean {
    const hand = document.activeElement as HTMLElement | null, held = this.node.contains(hand);
    if (!this.over.turn(by)) return false;
    this.render();
    this.node.scrollIntoView({ block: "start" });
    if (held && (!hand?.isConnected || hand.hidden)) this.node.querySelector<HTMLElement>(".leaf-title")?.focus({ preventScroll: true });
    this.ctx.recount();
    return true;
  }

  private close(): void {
    const closed = this.kept.page;
    if (closed === null) return;
    if (this.led()) { this.ctx.trail.back(); return; }
    const inHand = document.activeElement === document.body || this.node.contains(document.activeElement);
    this.kept.page = null;
    this.layer.set(false);
    this.render();
    scrollPage(this.kept.listAt);
    // The keyboard goes back to the page's row, or to the part where the list has none for it.
    const to = (name: string): HTMLElement | null => this.node.querySelector<HTMLElement>(name);
    if (inHand) (to(`.book-row[data-page="${closed}"]`) ?? to(".book-part[aria-pressed=\"true\"]"))?.focus({ preventScroll: true });
    this.ctx.recount();
  }

  private render(): void {
    const view = this.view;
    if (!view) return;
    const { kept } = this, chapter = kept.chapter();
    if (chapter?.part === "notes") kept.page = chapter.pages.at(-1)?.page ?? null;   // one page, which is the part
    if (chapter?.part === "journal" && kept.page === null) {
      const unread = new Set(kept.unread(view));
      kept.page = (chapter.pages.find((p) => unread.has(p.page)) ?? chapter.pages.at(-1))?.page ?? null;
    }
    const up = this.over.draw(view), runs = !up && chapter?.part === "happened";
    this.layer.set(up && chapter?.part !== "notes" && chapter?.part !== "journal");
    this.head.draw(view);   // after the page, which is read by being drawn
    this.over.node.hidden = !up;
    this.chronicle.node.hidden = !runs;
    this.front.node.hidden = up || runs;
    if (runs) this.chronicle.draw(view);
    else if (!up) this.front.draw(view);
    this.sayLost();
    if (runs && kept.goes) this.arrive();
  }

  private arrive(): void {
    this.kept.goes = false;
    this.node.scrollIntoView({ block: "start" });
    this.chronicle.focus();
  }

  private sayLost(): void {
    this.lost.show(this.kept.lost || (!this.chronicle.node.hidden && this.kept.daysLost.size > 0));
  }
}

export function bookTab(ctx: TabContext): Tab {
  return new BookTab(ctx);
}
