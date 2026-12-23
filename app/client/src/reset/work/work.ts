// The work page: what is new or changed, what is under way, what could be started (SC22), and a line to the cards that stand at
// their places (SC24).
import { el, keyed, place, rekey } from "../../ui/dom";
import { dayEntry } from "../mixes/entry";
import type { Tab, TabContext } from "../shell/home";
import { goneNodes, saidNodes } from "../party/ended";
import type { View } from "../shell/screen";
import { CardRow } from "./card";
import { endsOf, going, type Card } from "./facts";
import { Last } from "./last";
import { Looked } from "./looked";
import { queueList } from "../queue/list";

type Group = NonNullable<Card["group"]>;
const GROUPS: readonly { group: Group; word: "heading/new" | "heading/under_way" | "heading/could_start" }[] = [
  { group: "changed", word: "heading/new" }, { group: "under_way", word: "heading/under_way" }, { group: "could_start", word: "heading/could_start" },
];
const TICK_MS = 30_000;
/** While something has under a minute to go, its seconds are counted. */
const COUNT_MS = 1000;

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
  const day = dayEntry(ctx, ctx.toDay);
  const queue = queueList(ctx);
  const said = el("div", "work-said");
  said.setAttribute("role", "status");
  const last = new Last();
  node.append(said, day.node, queue.node, ...groups.map((g) => g.box), empty, standing);
  let rows = new Map<string, CardRow>();
  const places = new Map<string, { node: HTMLElement }>();
  let shown: View | null = null;

  /** A card that is news this visit, or whose job has just ended, stays with the news until the player leaves the page. */
  const groupOf = (c: Card, view: View): Group =>
    (looked.of(c.card).size > 0 || (view.opened === null && view.ended.some((e) => e.card === c.card) && !going(view, c)) ? "changed" : c.group !== null && c.group !== "changed" ? c.group : going(view, c) ? "under_way" : "could_start");

  function draw(sent: View): void {
    shown = sent;
    const view = last.of(sent, node.isConnected && document.visibilityState !== "hidden"), opening = view.opened !== null;
    looked.take(view.cards);
    drawSaid(opening ? view : null);
    const cards = view.cards.filter((c) => opening || c.group !== null);
    const steady = keepStill(node, rows);
    const next = rekey(cards, (c) => c.card, rows, (c) => new CardRow(ctx, looked, c.card));
    for (const [id, row] of rows) if (!next.has(id)) looked.drop(row.top);
    for (const [id, row] of next) if (!rows.has(id)) looked.follow(row.top);
    rows = next;
    for (const g of groups) {
      const mine = cards.filter((c) => groupOf(c, view) === g.group);
      g.gone.replaceChildren(...(g.group === "changed" && !opening ? goneNodes(ctx, view) : []));
      const n = mine.length + g.gone.childElementCount;
      g.title.replaceChildren(ctx.word(g.word), " ", el("span", "group-n", String(n)));
      g.box.hidden = n === 0;
      place(g.list, mine.map((c) => rows.get(c.card)!.node));
    }
    for (const c of cards) rows.get(c.card)!.draw(c, view);
    empty.textContent = groups.every((g) => g.box.hidden) ? ctx.word("work_empty") : "";
    empty.hidden = empty.textContent === "";
    day.draw(view);
    queue.draw(view);
    if (opening && view.queued.length === 1 && view.queued[0]!.kind === "run") queue.node.hidden = true;   // its card counts it down
    drawStanding(ctx, view, standing, places);
    steady();
    count();
  }

  let saying = "";
  /** Drawn only when it says something else, so that it is read out once. */
  function drawSaid(view: View | null): void {
    const nodes = view ? saidNodes(ctx, view) : [], now = view ? JSON.stringify(view.ended) : "";
    said.hidden = nodes.length === 0;
    if (now === saying) return;
    saying = now;
    said.replaceChildren(...nodes);
  }

  let counting: number | undefined;
  function count(): void {
    window.clearTimeout(counting);
    const soon = shown?.cards.some((c) => { const t = endsOf(shown!, c); return t !== null && t > ctx.now() && t - ctx.now() < 60; });
    if (soon) counting = window.setTimeout(() => { if (node.isConnected && shown) draw(shown); }, COUNT_MS);
  }

  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (!node.isConnected || !shown) return;
    draw(shown);
  };
  window.setTimeout(tick, TICK_MS);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") looked.hidden(); });
  return { node, draw, showCard: (card) => rows.get(card)?.show(), left: () => looked.left(), fresh: () => looked.fresh };
}

/** Holds what the player is at where it is on screen while cards move from group to group around it. */
function keepStill(page: HTMLElement, rows: Map<string, CardRow>): () => void {
  const at = page.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
  const row = at && Array.from(rows.values()).find((r) => r.node.contains(at));
  if (!at || !row) return () => undefined;
  const was = row.node.getBoundingClientRect().top;
  return () => {
    if (!row.node.isConnected) return;
    if (document.activeElement !== at) at.focus({ preventScroll: true });
    window.scrollBy(0, row.node.getBoundingClientRect().top - was);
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
