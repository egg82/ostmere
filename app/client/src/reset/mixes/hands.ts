// A phone's hands, by the thumb (SC78): a strip over the tabs with what is being done and its bar, the mix, and Next with its
// count. The last two open upward.
import { el, setText } from "../../ui/dom";
import { canPlan } from "../queue/plan";
import type { QueueList } from "../queue/list";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { endsOf, runOf, type Card } from "../work/facts";
import { hueOf } from "./bar";
import { drop } from "../shell/pick/drop";
import type { Drafts } from "./drafts";
import { byRule, mixList } from "./list/list";
import { daySays, type DaySays } from "./says";

const TICK_MS = 1000;

/** The job that the hands are on and that ends first: a tapped one has them all, and a mix's go on side by side. */
function doing(view: View): { card: Card; ends: number | null; hue: string } | null {
  const tapped = view.cards.find((c) => c.card === view.days[0]?.job) ?? view.cards.find((c) => runOf(view, c));
  const parts = view.mixes.find((m) => m.mix === view.days[0]?.running)?.parts ?? [];
  const at = (card: Card): number => parts.findIndex((p) => "card" in p && p.card === card.card);
  const mine = tapped ? [tapped] : view.cards.filter((c) => at(c) >= 0);
  return mine.flatMap((card) => {
    const ends = endsOf(view, card);
    return ends === null && !tapped ? [] : [{ card, ends, hue: tapped ? "" : hueOf(at(card)) }];
  }).sort((a, b) => a.ends! - b.ends!)[0] ?? null;
}

/** What opens stands on the strip, however tall large text has made it. */
function upward(strip: HTMLElement): (panel: HTMLElement) => void {
  return (panel) => { panel.style.bottom = `${window.innerHeight - strip.getBoundingClientRect().top}px`; };
}

/** The mix's name on a button, with the way its list opens. */
export function named(ctx: ScreenContext, button: HTMLButtonElement, name: HTMLElement, mix: string): void {
  setText(name, mix);
  button.setAttribute("aria-label", `${ctx.word("heading/which_mix")}: ${mix}`);
}

export function handsRow(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void, next: QueueList): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "th th-foot");
  const now = el("div", "th-now"), job = el("span", "th-job"), track = el("span", "th-bar"), done = el("i");
  const first = el("button", "th-open to-day first"), mix = el("button", "th-open th-mix"), count = el("button", "th-open th-next");
  const mixName = el("span", "th-name"), countName = el("span", "th-name");
  let owner = "", shown: View | null = null;
  for (const b of [first, mix, count]) b.type = "button";
  mix.append(mixName, el("span", "tq-chev"));
  count.append(countName, el("span", "tq-chev"));
  track.setAttribute("aria-hidden", "true");
  track.append(done);
  now.append(job, track);
  const mixes = mixList(ctx, drafts, mix, { edit: open, place: upward(node), className: "tq-up" });
  const queue = drop(count, "tq-up tq-queue", upward(node));
  next.leaving = () => { if (queue.popup.open) { queue.popup.shut(); count.focus(); } };
  node.append(now, first, mixes.node, queue.node, mixes.said);
  first.addEventListener("click", () => { open(owner, ""); });

  function draw(view: View): void {
    shown = view;
    const says = daySays(ctx, drafts, view), part = says !== null && partOpen(view, "mix");
    const queued = view.queued.length, there = queued > 0 || canPlan(view);
    node.hidden = !part && !there;
    owner = says?.owner ?? "";
    const none = view.mixes.length === 0;
    first.hidden = !part || !none;
    mix.hidden = !part || none;
    count.hidden = !there;
    setText(first, ctx.word("new_mix"));
    const day = view.days[0];
    const rule = day && day.job !== null ? byRule(ctx, day)[0] : undefined;   // a rule runs a job: it stands where the mix does
    named(ctx, mix, mixName, rule ?? view.mixes.find((m) => m.mix === (day?.running ?? day?.active))?.name ?? "");
    setText(countName, queued > 0 ? `${ctx.word("heading/queue")} ${queued}` : ctx.word("heading/queue"));
    mixes.draw(view, owner);
    if (mix.hidden) mixes.shut();
    mix.classList.toggle("glow", Boolean(says?.stopped));
    if (next.node.parentNode !== queue.panel) queue.panel.append(next.node);
    queue.panel.setAttribute("aria-label", ctx.word("heading/queue"));
    if (count.hidden) queue.popup.shut();
    else queue.popup.follow();
    drawJob(view, says);
  }

  function drawJob(view: View, says: DaySays | null): void {
    const on = doing(view), togo = on && on.ends !== null ? Math.max(0, on.ends - ctx.now()) : null;
    setText(job, says?.stopped || says?.over || on?.card.name || says?.idle || ctx.word("your_day"));
    now.className = `th-now ${on?.hue ?? ""}`;
    done.style.width = `${(on && togo !== null && on.card.work > 0 ? 1 - Math.min(1, togo / on.card.work) : 0) * 100}%`;
  }

  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) draw(shown);
  };
  window.setTimeout(tick, TICK_MS);
  return { node, draw };
}
