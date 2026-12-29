// The jobs on somebody else's day: the one that has every hour of it, which stands at the head (SC78), and those with a part of it,
// each a line under the mix's rows. The player's own stands on their strip.
import { el, keyed, setText } from "../../ui/dom";
import { hurtNow } from "../party/hurt";
import type { ScreenContext, View } from "../shell/screen";
import { timeBar } from "../work/bar";
import { handsText, hasHands, whenText } from "../work/facts";
import { fill } from "../places/townsrow";
import { makes, storeLine, unhad, type Line as Said } from "./editor/does";
import { rowWaits, shared, unsaid } from "./facts";
import { ruled, sayRuled } from "./list/list";

const TICK_MS = 1000;
type Card = View["cards"][number];

/** A job's name, its time left and its bar, in this node. */
function timed(ctx: ScreenContext, node: HTMLElement): (card: Card, view: View) => void {
  const name = el("span", "mt-job-name"), when = el("span", "mt-job-when"), bar = timeBar(ctx);
  node.append(name, " ", when, bar.node);
  return (card, view) => {
    setText(name, card.name);
    setText(when, whenText(ctx, card) ?? "");
    bar.draw(card, view);
  };
}

/** Draws `what` again each second while the node is on the page. */
function ticking<T>(node: HTMLElement, draw: (what: T) => void): (what: T) => void {
  let shown: { what: T } | null = null;
  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) draw(shown.what);
  };
  window.setTimeout(tick, TICK_MS);
  return (what) => {
    shown = { what };
    draw(what);
  };
}

/** The one job that has the player's hands, at the head in the place of the mix's split, with its rule where one runs it (SC78). */
export function headJob(ctx: ScreenContext): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "th-one in-hand"), name = el("span", "mt-job-name"), when = el("span", "mt-job-when"), bar = timeBar(ctx);
  node.append(name, " ", when, bar.node);
  const draw = ticking(node, (view: View) => {
    const card = hasHands(view), day = view.days[0];
    if (!card || !day) return;
    const hurt = hurtNow(ctx, view, "player");
    name.classList.toggle("hurt-until", hurt !== null);
    bar.node.hidden = when.hidden = hurt !== null;
    if (hurt !== null) { setText(name, hurt); return; }
    const by = day.job === card.card ? ruled(ctx, view, day) : null;
    if (by) sayRuled(name, by);
    else setText(name, card.name);
    setText(when, handsText(ctx, card));
    bar.draw(card, view);
  });
  return { node, draw };
}

export function wholeJob(ctx: ScreenContext): { node: HTMLElement; draw(view: View, owner: string): void } {
  const node = el("div", "mt-job"), show = timed(ctx, node), part = el("span", "mt-r");
  node.append(part);
  node.hidden = true;
  const draw = ticking(node, ({ view, owner }: { view: View; owner: string }) => {
    const day = owner === view.days[0]?.owner ? undefined : view.days.find((d) => d.owner === owner);
    const card = view.cards.find((c) => c.card === day?.job), has = day?.job_has ?? null;
    part.hidden = has === null;
    setText(part, has === null ? "" : `${shared(has)}%`);
    node.hidden = !card;
    if (card) show(card, view);
  });
  return { node, draw: (view, owner) => { draw({ view, owner }); } };
}

interface Line { node: HTMLElement; draw(of: Item, view: View): void }
type Item = { key: string; share: number; card: Card | null; name: string | null; store: Said | null; waits: HTMLElement[] };

/** A job's line, or a claim's, which is its name alone, or where the sheets have none, what it takes. A job's line says its first store
 *  as an open row of a mix does (831, 838). */
function line(ctx: ScreenContext, job: boolean): Line {
  const li = el("li", `mt plain mt-part${job ? "" : " mt-claim"}`), right = el("span", "mt-r"), part = el("span"), name = el("span", "mt-job-name"), waits = el("div", "mt-waits");
  const under = el("small", "mt-store"), rate = el("small");
  const show = job ? timed(ctx, li) : null;
  if (!show) li.append(name);
  right.append(part, rate);
  li.append(right, under, waits);
  const say = (node: HTMLElement, nodes: (Node | string)[]): void => { fill(node, nodes.map((n) => (typeof n === "string" ? n : n.textContent)), () => nodes); };
  return { node: li, draw: ({ card, share, name: said, store, waits: short }, view) => {
    waits.replaceChildren(...unsaid(short, store ? [store] : []));
    li.classList.toggle("waits", short.length > 0);
    say(under, store?.left ?? []);
    say(rate, store?.right ?? []);
    if (card) show!(card, view);
    else setText(name, said ?? ctx.word("claims", { n: shared(share) }));
    part.hidden = !card && said === null;
    setText(part, `${shared(share)}%`);
  } };
}

/** `held`: the jobs that are rows of the mix, and so no line here. */
export function partJobs(ctx: ScreenContext): { node: HTMLElement; draw(view: View, owner: string, held: View["mixes"][number]["parts"]): void } {
  const node = el("ul", "mt-list");
  let made = new Map<string, Line>();
  const draw = ticking(node, ({ view, owner, held }: { view: View; owner: string; held: View["mixes"][number]["parts"] }) => {
    const day = view.days.find((d) => d.owner === owner), rowed = new Set(held.flatMap((p) => (p.kind === "card" ? [p.card] : [])));
    const waits = rowWaits(ctx, view, day);
    const storeOf = (card: string): Said | null => {
      const [first] = makes(view, card);
      return first ? storeLine(ctx, { view, owner, was: "view", after: null }, first, card, false) : unhad(ctx, view, card)[0] ?? null;
    };
    const rows: Item[] = [
      ...(day?.job_parts ?? []).filter((line) => !rowed.has(line.card)).flatMap(({ card: id, share }) => view.cards.filter((c) => c.card === id).map((card) => ({ key: id, share, card, name: null, store: storeOf(id), waits: waits(id) }))),
      ...(day?.claims ?? []).map((c, i) => ({ key: `claim ${i} ${c.source}`, share: c.share, card: null, name: c.name, store: null, waits: [] })),
    ];
    made = keyed(node, rows, (r) => r.key, made, (r) => line(ctx, r.card !== null));
    for (const r of rows) made.get(r.key)!.draw(r, view);
  });
  return { node, draw: (view, owner, held) => { draw({ view, owner, held }); } };
}
