// The page when nothing plays: the newest question, the tabs, and the page of the one that is open. To add a tab, add its row to TABS.
import { phone, scrollPage, wide } from "../frame/scroll";
import { noteScreen } from "../../telemetry";
import { el, setText } from "../../ui/dom";
import { freshStores, storesTab } from "../head/storespage";
import { bookTab } from "../book/book";
import { keptOf } from "../book/kept";
import { browserStore, Drafts } from "../mixes/drafts";
import { handsRow } from "../mixes/hands";
import { dayOver } from "../mixes/over";
import { Newest } from "../questions/newest";
import { rulesTab } from "../mixes/rules/page";
import { placesTab } from "../places/list";
import { placePage } from "../places/page";
import { queueList, type QueueList } from "../queue/list";
import { TOWN } from "../places/town";
import { newCards, newOnTown, workPage } from "../work/work";
import { bookOpen, storesShown, townOpen } from "./parts";
import type { Screen, ScreenContext, TabId, View, Where } from "./screen";
import type { Frame } from "../frame/frame";
import { trailBar } from "./trail";
import { toTitle } from "./focus";
import type { WordId } from "./words";
import { opens } from "../sound/press";

export interface TabContext extends ScreenContext {
  /** Opens the mix page on this person's day, over the tab. A mix of "" is a new one, and `made` is told what it was saved as. */
  toDay(owner: string, mix?: string, made?: (mix: string) => void): void;
  /** The mixes as they were left, not saved. */
  readonly drafts: Drafts;
  /** A phone's strip by the thumb (mixes/hands.ts) and the Next it opens. Tasks, Stores and Town have them (983). */
  readonly hands: ReturnType<typeof handsRow>;
  readonly queue: QueueList;
  /** Over everything else in a wide page's panel (frame/frame.ts). */
  readonly lead: HTMLElement;
  /** The tab's screen has turned to another of its pages, or looked at something: its count and where the player is. */
  recount(): void;
}

export interface Tab extends Screen {
  /** How many new things of this view are still to be looked at, once the page has been open. `up`: it is open now. */
  fresh?(view: View, up: boolean): number;
  /** Brings this card on screen, with its sheet if `open`. The tab is open. */
  showCard?(card: string, open?: boolean): void;
  /** Opens Next at that job. */
  showNext?(card: string): void;
  /** Brings this skill's row on screen. The tab is open. */
  showSkill?(skill: string): void;
  /** Brings this store's row on screen, open. The tab is open. */
  showStore?(id: string, at?: string): void;
  /** Brings the work that is at this place on screen. The tab is open. */
  showWork?(): void;
  /** Turns to this person's day. The tab is open. */
  showDay?(owner: string): void;
  /** Opens this rule of the day that is up, or a new one that waits on the store. */
  showRule?(at: Pick<Where, "rule" | "store" | "filled">): void;
  /** Opens the Book on this page, or on this person's. The tab is open. `linked`: from a link, so Back leaves the Book. */
  showPage?(id: string, linked: boolean): void;
  /** The player tapped its button, whether or not it was up. */
  tapped?(): void;
}

interface TabRow {
  /** One of View.screens, which opens it, unless it has a `there` of its own. */
  readonly id: TabId;
  there?(view: View): boolean;
  readonly word: WordId;
  /** How many new things are on it. */
  count(view: View, ctx: ScreenContext): number;
  /** Who is idle on a mix the player set, in the words a screen reader hears, while the dot is on the tab (SC72). */
  idle?(view: View): WordId | null;
  make(ctx: TabContext): Tab;
}

const TABS: readonly TabRow[] = [
  { id: "work", word: "tab_work", count: newCards, idle: (view) => (view.days[0]?.stands_idle ? "hands_idle" : null), make: workPage },
  { id: "stores", word: "tab_stores", there: (view) => storesShown(view).length > 0, count: freshStores, make: storesTab },
  { id: "town", word: "tab_town", count: newOnTown, idle: (view) => (view.people.some((p) => p.stands_idle) ? "somebody_idle" : null), make: (ctx) => placePage(ctx, TOWN) },
  { id: "rules", word: "rules", count: () => 0, make: rulesTab },
  { id: "map", word: "tab_map", count: (view) => view.map.filter((s) => s.new).length, make: placesTab },
  { id: "book", word: "tab_book", count: (v, ctx) => keptOf(ctx.actions).unread(v).length, make: bookTab },
];

function tabButton(row: TabRow, tap: () => void) {
  const button = el("button", "tab");
  const word = el("span", "tab-word");
  const count = el("span", "tab-new");
  button.type = "button";
  button.dataset["tab"] = row.id;
  opens(button);
  const heard = el("span", "heard-only");
  button.append(word, count, heard);
  button.addEventListener("click", tap);
  return { row, button, word, count, heard, tab: null as Tab | null };
}

/** A tab's button: which is up, its name, and its count or New mark. */
function drawButton(ctx: ScreenContext, t: { row: TabRow; button: HTMLElement; word: HTMLElement; count: HTMLElement }, next: View, up: boolean, n: number): void {
  if (up) t.button.setAttribute("aria-current", "page");
  else t.button.removeAttribute("aria-current");
  setText(t.word, ctx.word(t.row.word));
  // a Book with Settings alone in it is not the Book opening: no New on it, and none spent
  const opens = next.screens.find((s) => s.screen === t.row.id)?.new === true && (t.row.id !== "book" || bookOpen(next));
  if (up) ctx.fresh.open(t.row.id, opens);
  const first = ctx.fresh.marked(t.row.id, opens);
  t.count.replaceChildren(...(n > 0 ? [String(n), el("span", "heard-only", ` ${ctx.word("new_entry")}`)] : first ? [ctx.word("new_entry")] : []));
  t.count.hidden = n === 0 && !first;
}

/** The dot of somebody idle, on every draw: looking doesn't clear it (SC72). */
function drawIdle(ctx: ScreenContext, t: ReturnType<typeof tabButton>, view: View): void {
  const said = t.row.idle?.(view) ?? null;
  t.button.classList.toggle("idle-mark", said !== null);
  setText(t.heard, said === null ? "" : ` ${ctx.word(said)}`);
}

/** The tabs there are. `town`: the `wide()` that Town last had something on it in. */
function tabsUp<T extends { row: TabRow }>(tabs: readonly T[], view: View, town: boolean | null): readonly T[] {
  const opened = tabs.filter((t) => (t.row.id === "book" ? bookOpen(view) : t.row.there?.(view) ?? view.screens.some((s) => s.screen === t.row.id)) && (t.row.id !== "town" || town === wide()));
  const first = opened.length > 0 ? opened : tabs.filter((t) => t.row.id === "town");
  // one column's settings are in the Book (SC79), so its tab is there from the start
  return wide() ? first : tabs.filter((t) => t.row.id === "book" || first.includes(t));
}

/** Turns to a page. A keyboard in `home` that the turn takes away is put at the page's title. */
function byTitle(home: HTMLElement, page: HTMLElement, turn: () => void): void {
  const byHand = home.contains(document.activeElement);
  turn();
  if (byHand && !home.contains(document.activeElement)) toTitle(page);
}

/** The day over a tab, opened by a link or not: what the link asked to have run after its Back is kept till then. */
function linkedDay(ctx: ScreenContext, node: HTMLElement, drafts: Drafts, redraw: () => void) {
  let returns: Where["back"];
  /** The last one a day was left with: a link's Back brings the day again, and its own Back still goes there. */
  let kept: Where["back"];
  const day = dayOver(ctx, node, drafts, () => {
    redraw();
    const back = returns;
    returns = undefined;
    back?.();
  });
  return {
    day,
    forget: (): void => { if (day.up) kept = returns; returns = undefined; },
    again: (): void => { returns = kept; },
    follow: (to: Where, open: (owner: string, mix?: string, made?: (mix: string) => void, part?: string) => void): void => {
      if (to.mix && to.part) drafts.tune(to.mix, to.part);
      open(to.id, to.mix, undefined, to.part);
      returns = to.back;
    },
  };
}

/** What every tab is given. The strip by the thumb and its Next are Tasks' to draw (work/work.ts); `lend` puts them under a phone's
 *  Stores and Town, in `page`. */
function tabContext(ctx: ScreenContext, own: Pick<TabContext, "toDay" | "recount" | "lead">, page: HTMLElement) {
  const drafts = new Drafts(browserStore()), queue = queueList(ctx), hands = handsRow(ctx, drafts, own.toDay, queue);
  const tabCtx: TabContext = { ...ctx, ...own, drafts, hands, queue };
  function lend(next: View): void {
    if (!phone()) { hands.node.remove(); return; }
    const seen = ctx.last.of(next, false);
    hands.draw(seen);
    queue.draw(seen, false);
    if (hands.node.parentNode !== page) page.append(hands.node);
  }
  return { tabCtx, lend };
}

/** Opens on the first tab there is, which is the work page. */
export function homeScreen(ctx: ScreenContext, frame: Frame): Screen {
  const node = el("div", "home-screen");
  const page = el("main", "tab-page");
  const nav = el("nav", "tabs");
  const newest = new Newest(ctx, () => { if (view && node.isConnected) { newest.draw(view, on!); recount(); } }, recount);
  const back = trailBar(ctx);
  const last = ctx.visited;
  const notes = el("div", "home-notes");
  let view: View | null = null;
  let on: TabRow["id"] | null = null;
  /** The `wide()` that Town last had something on it in: its tab stays while the page is so. */
  let town: boolean | null = null;
  const tabs = TABS.map((row) => tabButton(row, () => { ctx.more.close(); if (!node.isConnected) { ctx.toTab(row.id); return; } if (day.up) { forget(); day.close(); tabs.find((t) => t.row === row)!.button.focus({ preventScroll: true }); } if (row.id !== on) ctx.trail.clear(); go(row.id); open()?.tab?.tapped?.(); back.draw(); }));
  const { tabCtx, lend } = tabContext(ctx, { toDay, recount, lead: frame.lead }, page);
  nav.append(...tabs.map((t) => t.button));
  node.append(newest.node, notes, page, back.node);
  frame.control(node, page, nav, ctx.more.foot);
  const open = (): (typeof tabs)[number] | undefined => tabs.find((t) => t.row.id === on);

  const { day, forget, again, follow } = linkedDay(ctx, node, tabCtx.drafts, () => { if (view) draw(view); });

  function toDay(owner: string, mix?: string, made?: (mix: string) => void, part?: string): void {
    if (view) { open()?.tab?.away?.(); day.open(owner, view, mix, made, part); frame.draw(view, false); }
  }

  /** Only what a tab has: a card, a skill, the town's page, a store, a day's rules or a page of the Book. Another place opens over the page. */
  function goTo(to: Where): void {
    forget(); day.close();   // another link leaves the day: that is no Back
    if (to.page === "rules") { byTitle(node, page, () => { go("rules"); open()?.tab?.showDay?.(to.id); }); open()?.tab?.showRule?.(to); return; }
    if (to.page === "day") { follow(to, toDay); return; }
    if (to.page === "store") { go("stores"); open()?.tab?.showStore?.(to.id, to.at); return; }
    if (to.page === "book") { go("book"); open()?.tab?.showPage?.(to.id, true); return; }
    if (to.page === "skill" && frame.toSkill(to.id)) return;
    if (to.page === "place") { byTitle(node, page, () => { go("town"); scrollPage(0); }); if (to.part === "work_here") open()?.tab?.showWork?.(); return; }
    go(to.page === "skill" || view?.others_jobs.includes(to.id) ? "town" : "work");
    if (to.page === "skill") open()?.tab?.showSkill?.(to.id);
    else open()?.tab?.[to.page === "next" ? "showNext" : "showCard"]?.(to.id, to.open);
  }

  function go(id: TabRow["id"]): void {
    if (id === on || !view) return;
    open()?.tab?.left?.();
    on = id;
    last.tab = id;
    const t = open();
    if (!t) return;
    t.tab ??= t.row.make(tabCtx);
    page.replaceChildren(t.tab.node, ...(id === "work" ? [frame.talk.node] : []));
    scrollPage(0);
    draw(view);
    ctx.turned();
  }

  function draw(next: View): void {
    view = next;
    day.tidy(next); for (const t of tabs) drawIdle(ctx, t, next);
    if (day.up) { day.draw(next); frame.draw(next, false); noteScreen(where()); return; }
    if (townOpen(next)) town = wide();
    const usable = tabsUp(tabs, next, town);
    const wanted = usable.find((t) => t.row.id === last.tab);   // another than `on` when Back has put it there
    if ((on !== "rules" && !usable.some((t) => t.row.id === on)) || (wanted && wanted.row.id !== on)) { go((wanted ?? usable[0]!).row.id); return; }   // Town opens a day before the Rules tab is there (SC84)
    newest.draw(next, on!);
    open()?.tab?.draw(next);   // before the counts: the page knows what is still to be looked at
    if (on === "stores" || on === "town") lend(next);
    nav.hidden = usable.length < 2 && frame.hasRail;   // without a rail the bar holds the Book, from the first screen on
    for (const t of tabs) t.button.hidden = !usable.includes(t);
    recount();
    frame.draw(next, true);
    ctx.more.draw();
    back.draw();
    if (last.day !== null) { toDay(last.day.owner); again(); }   // Back to a day that a link led away from
  }
  function recount(): void {
    if (!view) return;
    noteScreen(where());
    for (const t of tabs) drawButton(ctx, t, view, t.row.id === on, (t.tab?.fresh?.(view, t.row.id === on) ?? t.row.count(view, ctx)) + (t.row.id === "work" ? newest.fresh(view) : 0));
  }
  function where(): string { return day.up ? "mixes" : open()?.tab?.where?.() ?? on!; }
  return { node, draw, where, goTo, away: () => { open()?.tab?.away?.(); }, left: () => { day.left(); open()?.tab?.left?.(); } };
}
