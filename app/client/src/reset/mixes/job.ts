// The jobs on somebody else's day: the one that has every hour of it, which stands at the head (SC78), and those with a part of it,
// each a line under the mix's rows. The player's own stands on their strip.
import { el, keyed, setText } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { timeBar } from "../work/bar";
import { whenText } from "../work/facts";
import { shared } from "./facts";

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

export function wholeJob(ctx: ScreenContext): { node: HTMLElement; draw(view: View, owner: string): void } {
  const node = el("div", "mt-job"), show = timed(ctx, node);
  node.hidden = true;
  const draw = ticking(node, ({ view, owner }: { view: View; owner: string }) => {
    const id = owner === view.days[0]?.owner ? null : view.days.find((d) => d.owner === owner)?.job;
    const card = view.cards.find((c) => c.card === id);
    node.hidden = !card;
    if (card) show(card, view);
  });
  return { node, draw: (view, owner) => { draw({ view, owner }); } };
}

export function partJobs(ctx: ScreenContext): { node: HTMLElement; draw(view: View, owner: string): void } {
  const node = el("ul", "mt-list");
  interface Line { node: HTMLElement; draw(card: Card, view: View, share: number): void }
  let made = new Map<string, Line>();
  const line = (): Line => {
    const li = el("li", "mt plain mt-part"), part = el("span", "mt-r"), show = timed(ctx, li);
    li.append(part);
    return { node: li, draw: (card, view, share) => { show(card, view); setText(part, `${shared(share)}%`); } };
  };
  const draw = ticking(node, ({ view, owner }: { view: View; owner: string }) => {
    const parts = view.days.find((d) => d.owner === owner)?.job_parts ?? [];
    const rows = parts.flatMap(({ card: id, share }) => view.cards.filter((c) => c.card === id).map((card) => ({ card, share })));
    made = keyed(node, rows, (r) => r.card.card, made, line);
    for (const r of rows) made.get(r.card.card)!.draw(r.card, view, r.share);
  });
  return { node, draw: (view, owner) => { draw({ view, owner }); } };
}
