// The work page: what is new or changed, what is under way, what could be started (SC22), and a line to the cards that stand at
// their places (SC24).
import { el, keyed, place, rekey } from "../../ui/dom";
import { dayEntry } from "../mixes/entry";
import type { Tab, TabContext } from "../shell/home";
import { goneNodes } from "../party/ended";
import type { View } from "../shell/screen";
import { CardRow } from "./card";
import { counter } from "./count";
import { going, type Card } from "./facts";
import { Looked } from "./looked";
import { saidList } from "./said";
import { Slots } from "./slots";
import { queueList } from "../queue/list";
import { queuePlan } from "../queue/plan";

type Group = NonNullable<Card["group"]>;
const GROUPS: readonly { group: Group; word: "heading/new" | "heading/under_way" | "heading/could_start" }[] = [
  { group: "changed", word: "heading/new" }, { group: "under_way", word: "heading/under_way" }, { group: "could_start", word: "heading/could_start" },
];
const TICK_MS = 30_000;

/** The cards the player hasn't looked at since they changed. */
export const newCards = (view: View): number => view.cards.filter((c) => c.group === "changed").length;

export function workPage(ctx: TabContext): Tab {
  const node = el("div", "work-page");
  const looked = new Looked(ctx);
  const groups = GROUPS.map(({ group, word }) => {
    const box = el("section", `work-group ${group}`);
    const title = el("h2", "group-title");
    const list = el("ul", "card-list");
    const gone = el("ul", "card-list gone");
    box.append(title, gone, list);
    return { group, word, box, title, gone, list };
  });
  const empty = el("p", "work-empty");
  const standing = el("nav", "standing");
  const day = dayEntry(ctx, ctx.drafts, ctx.toDay);
  const queue = queueList(ctx);
  const plan = queuePlan(ctx);
  const said = saidList(ctx);
  const count = counter(ctx, () => { if (node.isConnected && shown) draw(shown); });
  node.append(said.node, day.node, queue.node, plan.node, ...groups.map((g) => g.box), empty, standing);
  let rows = new Map<string, CardRow>();
  const slots = new Slots(GROUPS.map((g) => g.group));
  const places = new Map<string, { node: HTMLElement }>();
  let shown: View | null = null;

  /** Where a card goes as the page is opened: one that is news this visit, or whose job has just ended, with the news.
   *  In the opening the rest stand still, whatever is under way: a card done over and over would change groups at every tap. */
  const groupOf = (c: Card, view: View): Group =>
    (looked.of(c.card).size > 0 || (view.opened === null && view.ended.some((e) => e.card === c.card) && !going(view, c)) ? "changed" : view.opened !== null ? "could_start" : c.group !== null && c.group !== "changed" ? c.group : going(view, c) ? "under_way" : "could_start");

  /** The view on screen as the browser came back: what the server says next is still part of coming back. */
  let back: { view: View; presses: number } | null = null;
  let late: number | undefined;

  function draw(sent: View): void {
    if (back && sent !== back.view) {
      if (ctx.press.count === back.presses) slots.forget();
      back = null;
    }
    shown = sent;
    const view = ctx.last.of(sent, node.isConnected && document.visibilityState !== "hidden"), opening = view.opened !== null;
    looked.take(view.cards, opening);
    said.draw(opening ? view : null);
    const there = new Map(view.cards.map((c) => [c.card, c]));
    // one that has gone to its place stands here until the page is opened again
    const cards = view.cards.filter((c) => opening || c.group !== null || slots.has(c.card));
    const wanted = new Map(cards.map((c) => [c.card, groupOf(c, view)]));
    const wait = ctx.press.wait(), opened = slots.open;
    const stand = slots.take(wanted, wait === 0);
    window.clearTimeout(late);
    if (slots.waits(wanted)) late = window.setTimeout(() => { if (node.isConnected && shown) { draw(shown); ctx.recount(); } }, wait);
    const steady = keepStill(node, rows, (id) => opened && slots.has(id));   // none as the page is opened
    const next = rekey(Array.from(stand.values()).flat(), (id) => id, rows, (id) => new CardRow(ctx, looked, id));
    for (const [id, row] of rows) if (!next.has(id)) looked.drop(row.top);
    for (const [id, row] of next) if (!rows.has(id)) looked.follow(row.top);
    rows = next;
    for (const g of groups) {
      const mine = stand.get(g.group)!;
      g.gone.replaceChildren(...(g.group === "changed" && !opening ? goneNodes(ctx, { ...view, ended: view.ended.filter((e) => !rows.has(e.card)) }) : []));
      const n = mine.length + g.gone.childElementCount;
      g.title.replaceChildren(ctx.word(g.word), " ", el("span", "group-n", String(n)));
      g.title.hidden = opening && g.group === "could_start";
      g.box.hidden = n === 0;
      place(g.list, mine.map((id) => rows.get(id)!.node));
    }
    for (const [id, row] of rows) {
      const c = there.get(id);
      // one that is over stands as it was until it may go, and can't be tapped
      row.node.classList.toggle("over", !c);
      if (c) { row.node.removeAttribute("inert"); row.draw(c, view); } else row.node.setAttribute("inert", "");
    }
    empty.textContent = groups.every((g) => g.box.hidden) ? ctx.word("work_empty") : "";
    empty.hidden = empty.textContent === "";
    day.draw(view);
    queue.draw(view);
    if (opening && view.queued.every((q) => q.kind === "run" && rows.has(q.card))) queue.node.hidden = true;   // their cards say it
    plan.draw(view);
    drawStanding(ctx, view, standing, places);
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
    slots.forget();
    draw(shown);
    ctx.recount();
  });
  return { node, draw, showCard: (card) => rows.get(card)?.show(), away: () => slots.forget(), left: () => { slots.forget(); looked.left(); }, fresh: () => looked.fresh((card) => !slots.open || slots.has(card)) };
}

/** Holds what is on screen where it is while cards come and go: by the card with the focus, or, when none in view has it, on a
 *  scrolled page by the first card in view that `stays`. The browser's own scroll anchoring is off (work.css). */
function keepStill(page: HTMLElement, rows: Map<string, CardRow>, stays: (card: string) => boolean): () => void {
  const at = page.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
  const had = at ? Array.from(rows.values()).find((r) => r.node.contains(at)) : undefined;
  const inView = (r: CardRow): boolean => {
    const box = r.node.getBoundingClientRect();
    return box.bottom > 0 && box.top < window.innerHeight;
  };
  const row = had && (window.scrollY === 0 || inView(had)) ? had
    : window.scrollY > 0 ? Array.from(rows).find(([id, r]) => stays(id) && inView(r))?.[1] : undefined;
  const was = row?.node.getBoundingClientRect().top ?? 0;
  return () => {
    if (had?.node.isConnected && at && document.activeElement !== at) at.focus({ preventScroll: true });
    if (row?.node.isConnected) window.scrollBy(0, row.node.getBoundingClientRect().top - was);
  };
}

function drawStanding(ctx: TabContext, view: View, nav: HTMLElement, made: Map<string, { node: HTMLElement }>): void {
  const at = new Map<string, { id: string; name: string; n: number }>();
  for (const c of view.cards.filter((x) => x.group === null && view.opened === null)) {
    if (c.at_place) at.set(c.at_place.id, { ...c.at_place, n: (at.get(c.at_place.id)?.n ?? 0) + 1 });
  }
  const rows = keyed(nav, Array.from(at.values()), (p) => p.id, made, (p) => {
    const node = el("button", "to-place");
    node.type = "button";
    node.addEventListener("click", () => { ctx.goTo({ page: "place", id: p.id }); });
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
