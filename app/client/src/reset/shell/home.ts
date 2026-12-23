// The page when nothing plays: the newest question, the tabs, and the page of the one that is open. To add a tab, add its row to TABS.
import { noteScreen } from "../../telemetry";
import { el, setText } from "../../ui/dom";
import { dayOver } from "../mixes/over";
import { Newest } from "../questions/newest";
import { placesTab } from "../places/list";
import { placePage, TOWN } from "../places/page";
import { putNotes } from "../talk/notes";
import { Talk } from "../talk/talk";
import { newCards, workPage } from "../work/work";
import { bookScreen } from "./book";
import type { Screen, ScreenContext, View, Where } from "./screen";
import type { WordId } from "./words";

export interface TabContext extends ScreenContext {
  /** Opens the mix page on this person's day, over the tab. */
  toDay(owner: string): void;
}

export interface Tab extends Screen {
  /** How many new things are still to be looked at, once the page has been open. */
  fresh?(): number;
  /** Opens this card and brings it on screen. The tab is open. */
  showCard?(card: string): void;
}

interface TabRow {
  /** Which of View.screens opens it. */
  readonly id: View["screens"][number]["screen"];
  readonly word: WordId;
  /** How many new things are on it. */
  count(view: View): number;
  make(ctx: TabContext): Tab;
}

const TABS: readonly TabRow[] = [
  { id: "work", word: "tab_work", count: newCards, make: workPage },
  { id: "town", word: "tab_town", count: () => 0, make: (ctx) => placePage(ctx, TOWN, ctx.toDay) },
  { id: "map", word: "tab_map", count: (view) => view.map.filter((s) => s.new).length, make: placesTab },
  { id: "book", word: "tab_book", count: () => 0, make: bookScreen },
];

/** A tab's button: which is up, its name, and its count or New mark. */
function drawButton(ctx: ScreenContext, t: { row: TabRow; button: HTMLElement; word: HTMLElement; count: HTMLElement }, next: View, up: boolean, n: number): void {
  if (up) t.button.setAttribute("aria-current", "page");
  else t.button.removeAttribute("aria-current");
  setText(t.word, ctx.word(t.row.word));
  const opens = next.screens.find((s) => s.screen === t.row.id)?.new === true;
  if (up) ctx.fresh.open(t.row.id, opens);
  const first = ctx.fresh.marked(t.row.id, opens);
  t.count.replaceChildren(...(n > 0 ? [String(n), el("span", "heard-only", ` ${ctx.word("new_entry")}`)] : first ? [ctx.word("new_entry")] : []));
  t.count.hidden = n === 0 && !first;
}

/** Opens on the first tab there is, which is the work page. */
export function homeScreen(ctx: ScreenContext, last: { tab: View["screens"][number]["screen"] | null }): Screen {
  const node = el("div", "home-screen");
  const page = el("main", "tab-page");
  const nav = el("nav", "tab-bar");
  const newest = new Newest(ctx);
  const notes = el("div", "home-notes");
  const talk = new Talk(ctx);
  let view: View | null = null;
  let on: TabRow["id"] | null = null;
  const tabs = TABS.map((row) => {
    const button = el("button", "tab");
    const word = el("span", "tab-word");
    const count = el("span", "tab-new");
    button.type = "button";
    button.dataset["tab"] = row.id;
    button.append(word, count);
    button.addEventListener("click", () => { go(row.id); });
    return { row, button, word, count, tab: null as Tab | null };
  });
  const tabCtx: TabContext = { ...ctx, toDay };
  nav.append(...tabs.map((t) => t.button));
  node.append(newest.node, notes, talk.node, page, nav);
  const open = (): (typeof tabs)[number] | undefined => tabs.find((t) => t.row.id === on);

  const day = dayOver(ctx, node, () => { if (view) draw(view); });

  function toDay(owner: string): void {
    if (view) day.open(owner, view);
  }

  /** Only a card: a place opens over the page, and a store above it. */
  function goTo(to: Where): void {
    day.close();
    go("work");
    open()?.tab?.showCard?.(to.id);
  }

  function go(id: TabRow["id"]): void {
    if (id === on || !view) return;
    open()?.tab?.left?.();
    on = id;
    last.tab = id;
    const t = open();
    if (!t) return;
    t.tab ??= t.row.make(tabCtx);
    page.replaceChildren(t.tab.node);
    window.scrollTo(0, 0);
    draw(view);
    ctx.turned();
  }

  function draw(next: View): void {
    view = next;
    if (day.up) { day.draw(next); noteScreen(where()); return; }
    const opened = tabs.filter((t) => next.screens.some((s) => s.screen === t.row.id));
    const usable = opened.length > 0 ? opened : tabs.filter((t) => t.row.id === "town");
    if (!usable.some((t) => t.row.id === on)) { go((usable.find((t) => t.row.id === last.tab) ?? usable[0]!).row.id); return; }
    newest.draw(next);
    putNotes(notes, ctx.notes.loose(ctx, next));
    talk.draw(next);
    open()?.tab?.draw(next);   // before the counts: the page knows what is still to be looked at
    noteScreen(where());
    nav.hidden = usable.length < 2;
    for (const t of tabs) {
      const n = t.tab?.fresh?.() ?? t.row.count(next);
      t.button.hidden = !usable.includes(t);
      drawButton(ctx, t, next, t.row.id === on, n);
    }
  }
  function where(): string {
    return day.up ? "mixes" : open()?.tab?.where?.() ?? on!;
  }
  return { node, draw, where, goTo, left: () => { day.left(); open()?.tab?.left?.(); } };
}
