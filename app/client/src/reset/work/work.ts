// The work page: what is new or changed, what is under way, what could be started (SC22), and a line to the cards that stand at
// their places (SC24).
import { el, keyed } from "../../ui/dom";
import { dayEntry } from "../mixes/entry";
import { handsRow } from "../mixes/hands";
import { phone, wide } from "../frame/scroll";
import type { Tab, TabContext } from "../shell/home";
import type { View } from "../shell/screen";
import { counter } from "./count";
import { Deck } from "./deck";
import { everyDay } from "./every/day";
import { TOWN } from "../places/town";
import { othersWaiting, tasksOf, type Card } from "./facts";
import { Looked, newsOf, toldAlready } from "./looked";
import { queueList } from "../queue/list";

const TICK_MS = 30_000;

const news = (cards: Card[], opening: boolean): number => cards.filter((c) => !everyDay(c) && newsOf(c, opening).length > 0 && !toldAlready(c)).length;
/** The cards the player hasn't looked at since they changed, on Tasks and in Town's jobs for others. */
export const newCards = (view: View): number => news(tasksOf(view).cards, view.opened !== null);
export const newOnTown = (view: View): number => news(othersWaiting(view), view.opened !== null);

export function workPage(ctx: TabContext): Tab {
  const node = el("div", "work-page");
  const looked = new Looked(ctx);
  const deck = new Deck(ctx, node, looked, () => { if (node.isConnected && shown) { draw(shown); ctx.recount(); } });
  const empty = el("p", "work-empty");
  const standing = el("nav", "standing");
  const queue = queueList(ctx);
  const entry = dayEntry(ctx, ctx.drafts, ctx.toDay), hands = handsRow(ctx, ctx.drafts, ctx.toDay, queue);
  const count = counter(ctx, () => { if (node.isConnected && shown) draw(shown); });
  node.append(entry.node, ...deck.boxes, empty, standing);
  const places = new Map<string, { node: HTMLElement }>();
  let shown: View | null = null;

  /** The view on screen as the browser came back: what the server says next is still part of coming back. */
  let back: { view: View; presses: number } | null = null;
  let late: number | undefined;

  function draw(sent: View): void {
    if (back && sent !== back.view) {
      if (ctx.press.count === back.presses) deck.forget();
      back = null;
    }
    shown = sent;
    const view = ctx.last.of(sent, node.isConnected && document.visibilityState !== "hidden"), opening = view.opened !== null;
    const tasks = tasksOf(view);
    looked.take(tasks.cards, opening);
    const steady = deck.draw(tasks);
    drawStanding(ctx, tasks, standing, places);
    empty.textContent = standing.hidden && deck.boxes.every((box) => box.hidden) ? ctx.word("work_empty") : "";
    empty.hidden = empty.textContent === "";
    const over = wide() ? ctx.lead : node;   // a wide page has it over everything in the panel, as today's hands row
    const [day, other] = phone() ? [hands, entry] : [entry, hands];
    other.node.remove();
    if (day.node.parentNode !== over) over.prepend(day.node);
    day.draw(view);
    queue.draw(view, !phone());
    const under = day.node.parentNode === node;   // one column: Next stands under the mix
    if (!phone() && (under ? day.node.nextElementSibling : node.firstElementChild) !== queue.node) {
      if (under) day.node.after(queue.node);
      else node.prepend(queue.node);
    }
    steady();
    count(view);
  }

  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (!node.isConnected || !shown) return;
    draw(shown);
  };
  window.setTimeout(tick, TICK_MS);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") { looked.hidden(); return; }
    if (!node.isConnected || !shown) return;
    back = { view: shown, presses: ctx.press.count };
    deck.forget();
    draw(shown);
    ctx.recount();
  });
  const fresh = (view: View, up: boolean): number => {
    if (!up) looked.takeClosed(tasksOf(view).cards, view.opened !== null);
    return looked.fresh((card) => deck.shows(card));
  };
  const showNext = (card: string): void => { if (phone()) hands.openNext(card); else queue.bring(card); };
  return { node, draw, fresh, showNext, showCard: (card) => deck.row(card)?.bring(), away: () => deck.leave(), left: () => { deck.leave(); looked.left(); } };
}

function drawStanding(ctx: TabContext, view: View, nav: HTMLElement, made: Map<string, { node: HTMLElement }>): void {
  const at = new Map<string, { id: string; name: string; n: number }>();
  for (const c of view.cards.filter((x) => x.group === null && x.at_place?.id !== TOWN && view.opened === null)) {
    if (c.at_place) at.set(c.at_place.id, { ...c.at_place, n: (at.get(c.at_place.id)?.n ?? 0) + 1 });
  }
  const rows = keyed(nav, Array.from(at.values()), (p) => p.id, made, (p) => {
    const node = el("button", "to-place");
    node.type = "button";
    node.addEventListener("click", () => { ctx.goTo({ page: "place", id: p.id, part: "work_here" }); });
    return { node };
  });
  made.clear();
  for (const p of at.values()) {
    const row = rows.get(p.id)!;
    row.node.replaceChildren(el("span", "place-name", p.name), " ", el("span", "goes-on", ctx.word("goes_on_here", { n: String(p.n) })));
    made.set(p.id, row);
  }
  nav.hidden = at.size === 0;
}
