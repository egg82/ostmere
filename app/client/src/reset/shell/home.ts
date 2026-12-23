// The page when nothing plays: the newest question, the tabs, and the page of the one that is open. To add a tab, add its row to TABS.
import { Layer } from "../../ui/back";
import { el, setText } from "../../ui/dom";
import { Drafts } from "../mixes/drafts";
import { MixPage } from "../mixes/page";
import { Newest } from "../questions/newest";
import { newCards, workPage } from "../work/work";
import type { Screen, ScreenContext, View } from "./screen";
import { townScreen } from "./town";
import type { WordId } from "./words";

export interface TabContext extends ScreenContext {
  /** Goes to a place's own page. */
  toPlace(place: string): void;
  /** Opens the mix page on this person's day, over the tab. */
  toDay(owner: string): void;
}

export interface Tab extends Screen {
  /** How many new things are still to be looked at, once the page has been open. */
  fresh?(): number;
  /** Shows this place's page. The tab is open. */
  showPlace?(place: string): void;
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
  { id: "town", word: "tab_town", count: () => 0, make: townScreen },
];

/** Opens on the first tab there is, which is the work page. */
export function homeScreen(ctx: ScreenContext, last: { tab: View["screens"][number]["screen"] | null }): Screen {
  const node = el("div", "home-screen");
  const page = el("main", "tab-page");
  const nav = el("nav", "tab-bar");
  const newest = new Newest(ctx);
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
  const tabCtx: TabContext = { ...ctx, toPlace: (place) => { go("town"); open()?.tab?.showPlace?.(place); }, toDay };
  nav.append(...tabs.map((t) => t.button));
  node.append(newest.node, page, nav);
  const open = (): (typeof tabs)[number] | undefined => tabs.find((t) => t.row.id === on);

  const days = new MixPage(ctx, new Drafts(browserStore()), () => { closeDay(); });
  const layer = new Layer(() => { closeDay(); });
  let cameFrom = 0;

  function toDay(owner: string): void {
    if (!view) return;
    cameFrom = window.scrollY;
    layer.set(true);
    days.show(owner);
    node.replaceChildren(days.node);
    window.scrollTo(0, 0);
    days.draw(view);
  }

  function closeDay(): void {
    if (!days.node.isConnected) return;
    layer.set(false);
    node.replaceChildren(newest.node, page, nav);
    if (view) draw(view);
    window.scrollTo(0, cameFrom);
    page.querySelector<HTMLElement>(".to-day")?.focus({ preventScroll: true });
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
  }

  function draw(next: View): void {
    view = next;
    if (days.node.isConnected) { days.draw(next); return; }
    const opened = tabs.filter((t) => next.screens.some((s) => s.screen === t.row.id));
    const usable = opened.length > 0 ? opened : tabs.filter((t) => t.row.id === "town");
    if (!usable.some((t) => t.row.id === on)) { go((usable.find((t) => t.row.id === last.tab) ?? usable[0]!).row.id); return; }
    newest.draw(next);
    open()?.tab?.draw(next);   // before the counts: the page knows what is still to be looked at
    nav.hidden = usable.length < 2;
    for (const t of tabs) {
      const n = t.tab?.fresh?.() ?? t.row.count(next);
      t.button.hidden = !usable.includes(t);
      if (t.row.id === on) t.button.setAttribute("aria-current", "page");
      else t.button.removeAttribute("aria-current");
      setText(t.word, ctx.word(t.row.word));
      t.count.replaceChildren(...(n > 0 ? [String(n), el("span", "heard-only", ` ${ctx.word("new")}`)] : []));
      t.count.hidden = n === 0;
    }
  }
  return { node, draw, left: () => { layer.set(false); open()?.tab?.left?.(); } };
}

/** Null where the browser refuses to keep anything. */
function browserStore(): Storage | null {
  try {
    return window.localStorage ?? null;
  } catch {
    return null;
  }
}
