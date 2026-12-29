// The Book's tab (SC51, SC52, SC73): the parts, the chronicle, a part's list or one page, and the bar (bar.ts). The journal
// has no list: it is up at its newest page, or the first new one, and the arrows turn it. The tab leads to the first new
// page, and with none to the chronicle; "Next new" goes on from there. The mark and every link open a page by showPage().
import { scrollPage } from "../frame/scroll";
import { el } from "../../ui/dom";
import { Layer } from "../../ui/back";
import type { Tab, TabContext } from "../shell/home";
import { bookOpen } from "../shell/parts";
import type { View } from "../shell/screen";
import { bar, type BarShows } from "./bar";
import { Chronicle } from "./chronicle";
import { days } from "./days";
import { faces } from "./faces";
import { front } from "./front";
import { head } from "./head";
import { keptOf, type BookPage, type Kept, type Part } from "./kept";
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
  private readonly faces: ReturnType<typeof faces>;
  private readonly lost: ReturnType<typeof lost>;
  private readonly frame = el("div", "bf");
  private readonly page = el("div", "bf-page");
  private readonly days = days((page) => { this.toDay(page); });
  private readonly bar: ReturnType<typeof bar>;

  constructor(private readonly ctx: TabContext) {
    const kept = this.kept = keptOf(ctx.actions);
    this.head = head(ctx, kept, (part) => { this.toPart(part); });
    this.chronicle = new Chronicle(ctx, kept, () => { this.sayLost(); this.drawWay(); });
    this.front = front(ctx, kept);
    this.faces = faces(ctx, kept, (page) => { this.open(page); });
    this.over = over(ctx, kept, () => { this.close(); },
      (by) => { this.turn(by); }, () => { this.render(); this.ctx.recount(); },
      () => this.led());
    this.lost = lost(ctx, () => {
      const words = kept.lost;
      kept.lost = false;
      if (!words) this.chronicle.again();
      if (this.view) this.draw(this.view);
    });
    this.bar = bar(ctx, () => { this.nextNew(); });
    this.page.append(this.lost.node, this.chronicle.node, this.front.node, this.over.node);
    this.frame.append(this.head.node, this.days.node, this.faces.node, this.page, this.bar.node);
    this.node.append(this.frame);
    this.page.addEventListener("scroll", () => { kept.pageAt = this.page.scrollTop; });
    this.node.addEventListener("keydown", (e) => {
      const by = e.key === "ArrowLeft" ? -1 : e.key === "ArrowRight" ? 1 : null;
      if (by === null || e.altKey || e.ctrlKey || e.metaKey) return;   // Alt and an arrow is the browser's own Back
      if (this.turn(by)) e.preventDefault();
    });
  }

  /** A new day that is up already is new until its last page: on to the next of them. */
  private nextNew(): void {
    if (!this.view) return;
    const first = this.kept.unread(this.view)[0] ?? null;
    if (first !== null && first === this.kept.page && this.kept.part === "journal" && this.turn(1)) return;
    this.open(first);
  }

  draw(view: View): void {
    this.view = view;
    this.frame.classList.toggle("bare", !bookOpen(view));
    if (!bookOpen(view)) { this.head.draw(view); return; }   // the settings alone, until a part has something
    void this.kept.fetch(view)?.then(() => { if (this.view === view && this.node.isConnected) this.arrived(view); });
    this.render();
  }

  tapped(): void {
    if (!this.view || !bookOpen(this.view)) return;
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
    if (this.kept.page === null) this.kept.listAt = this.faces.node.scrollTop;
    if (this.kept.part !== found.chapter.part) this.kept.listAt = 0;
    this.kept.part = found.chapter.part;
    this.kept.page = found.page.page;
    this.kept.linked = linked ? found.page.page : null;
    this.kept.pageAt = 0;
    this.kept.cutAt = null;
    this.render();
    this.node.scrollIntoView({ block: "start" });   // the home screen's newest question and the rest stand above it
    this.node.querySelector<HTMLElement>(".leaf-title")?.focus();   // which brings it into view where large text has the parts fill the screen
    this.ctx.recount();
  }

  /** A page of the journal onward or back. The keyboard stays on the button or part it was on, while that is still there. */
  private turn(by: -1 | 1): boolean {
    const hand = document.activeElement as HTMLElement | null, held = this.node.contains(hand);
    if (!this.over.turn(by)) return false;
    this.kept.pageAt = 0;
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
    scrollPage(0);
    this.faces.node.scrollTop = this.kept.listAt;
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
      const first = chapter.pages.find((p) => unread.has(p.page));
      kept.page = (first ?? chapter.pages.at(-1))?.page ?? null;
      kept.cutAt = first ? null : "end";   // with nothing new, the journal's end
    }
    const up = this.over.draw(view), runs = !up && chapter?.part === "happened";
    this.layer.set(up && chapter?.part !== "notes" && chapter?.part !== "journal");
    this.head.draw(view);   // after the page, which is read by being drawn
    this.over.node.hidden = !up;
    this.chronicle.node.hidden = !runs;
    const people = chapter?.part === "people" && chapter.pages.length > 0;
    this.faces.node.hidden = !people;
    this.front.node.hidden = up || runs || people;
    this.frame.classList.toggle("faces", people && !kept.lost);
    this.frame.classList.toggle("person-up", people && up);
    if (runs) this.chronicle.draw(view);
    else if (people) this.faces.draw(view);
    else if (!up) this.front.draw(view);
    this.sayLost();
    if (runs && kept.goes) this.arrive();
    this.drawWay();
    if (up) this.page.scrollTop = kept.pageAt;
  }

  private dayPages(): readonly BookPage[] {
    return this.kept.book?.chapters.find((c) => c.part === "happened")?.pages ?? [];
  }

  /** The bar and the sheet of days, which is there from 8 days: more than one row of a phone's. */
  private drawWay(): void {
    const view = this.view;
    if (!view) return;
    const { kept } = this, pages = this.dayPages(), runs = !this.chronicle.node.hidden;
    const many = runs && pages.length >= 8, marked = many ? this.chronicle.marked() : null;
    if (!many) kept.sheet = false;
    this.frame.classList.toggle("three", many || !this.faces.node.hidden);
    this.frame.classList.toggle("sheet-up", kept.sheet);
    const shown = !this.days.node.hidden;
    this.days.node.hidden = !many;
    if (many) this.days.draw(pages, marked);
    if (many && !shown) this.days.reveal();
    this.bar.draw(runs ? (many ? this.daysWay(pages, marked) : null) : this.over.way(), kept.unread(view).length > 0);
  }

  private daysWay(pages: readonly BookPage[], marked: string | null): BarShows {
    const at = pages.findIndex((p) => p.page === marked);
    const to = (page: BookPage | undefined): (() => void) | null => (page ? () => { this.toDay(page.page); } : null);
    return {
      kind: "days", back: to(pages[at - 1]), on: to(pages[at + 1]), open: this.kept.sheet,
      sheet: () => {
        this.kept.sheet = !this.kept.sheet;
        this.drawWay();
        if (this.kept.sheet) this.days.reveal();
      },
    };
  }

  private toDay(page: string): void {
    this.kept.toDay(page);
    this.render();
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
