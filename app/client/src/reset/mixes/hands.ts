// A phone's hands, by the thumb (SC78): a strip over the tabs with what is being done and its bar, the mix, and Next with its
// count. The last two open upward.
import { el, setText } from "../../ui/dom";
import { hurtNow } from "../party/hurt";
import { waitingIn } from "../queue/entries";
import { bareNext, nextStands } from "../queue/plan";
import type { QueueList } from "../queue/list";
import { heldAt, UNITS_PER_ITEM } from "../shell/amounts";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { timeBar } from "../work/bar";
import { everyDay } from "../work/every/day";
import { dayJob, endsOf, firstFull, handsText, hasHands, hoursOn, inHand, shareDone, type Job } from "../work/facts";
import { hueOf } from "./bar";
import { beside } from "../shell/pick/beside";
import { drop } from "../shell/pick/drop";
import type { Drafts } from "./drafts";
import { byRule, mixList } from "./list/list";
import { daySays, type DaySays } from "./says";

const TICK_MS = 1000;

/** An everyday job has no end: under a mix it fills one of what it makes over and over (851). The end of the fill that it is in. */
function fillEnds({ fill }: Job, now: number): number | null {
  return fill && fill.rate > 0 ? now + (UNITS_PER_ITEM - heldAt(fill, now) % UNITS_PER_ITEM) / fill.rate : null;
}

/** The job that the hands are on and that ends first: a whole-day or a tapped one has them all, and a mix's go on side by side. A stopped mix has none (SC43). */
export function doing(view: View, now: number): { card: Job; ends: number | null; done: number; hue: string } | null {
  const long = dayJob(view);
  if (long) return { card: long, ends: endsOf(long), done: shareDone(long, now), hue: "" };
  const tapped = inHand(view) ?? hoursOn(view);
  const running = view.mixes.find((m) => m.mix === view.days[0]?.running);
  const parts = running && !running.retired ? running.parts : [];
  const at = (card: Job): number => parts.findIndex((p) => "card" in p && p.card === card.card);
  const mine = tapped ? [tapped] : view.cards.filter((c) => at(c) >= 0);
  return mine.flatMap((card) => {
    const end = endsOf(card), filling = tapped || end !== null || !everyDay(card) ? null : fillEnds(card, now);
    const ends = end ?? filling;
    if (ends === null && !tapped) return [];
    const done = filling !== null ? heldAt(card.fill!, now) % UNITS_PER_ITEM / UNITS_PER_ITEM : shareDone(card, now);
    return [{ card, ends, done, hue: tapped ? "" : hueOf(at(card)) }];
  }).sort((a, b) => a.ends! - b.ends!)[0] ?? null;
}

/** Each word a box of its own: one wider than the strip's room ends in an ellipsis and is never broken over two lines. */
function sayWords(node: HTMLElement, text: string): void {
  if (node.textContent === text) return;
  node.replaceChildren(...text.split(" ").flatMap((word, i) => [...(i > 0 ? [" "] : []), el("span", "th-word", word)]));
}

/** What opens stands on the strip, however tall large text has made it. */
function upward(strip: HTMLElement): (panel: HTMLElement) => void {
  return (panel) => { panel.style.bottom = `${window.innerHeight - strip.getBoundingClientRect().top}px`; };
}

/** The mix's name on a button, with the way its list opens. */
export function named(ctx: ScreenContext, button: HTMLButtonElement, name: HTMLElement, mix: string): void {
  const which = ctx.word("heading/which_mix");
  setText(name, mix || which);   // none is on: the button still opens the list (984)
  button.setAttribute("aria-label", mix ? `${which}: ${mix}` : which);
}

/** `openNext`: what "Next" opens, at that job. */
export function handsRow(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void, next: QueueList): { node: HTMLElement; draw(view: View): void; openNext(card: string): void } {
  const node = el("div", "th th-foot");
  const now = el("div", "th-now"), job = el("span", "th-job"), full = el("span", "th-full"), time = el("span", "th-time"), track = el("span", "th-bar"), done = el("i"), ground = timeBar(ctx);
  const first = el("button", "th-open to-day first"), mix = el("button", "th-open th-mix"), count = el("button", "th-open th-next");
  const mixName = el("span", "th-name"), countName = el("span", "th-name");
  let owner = "", shown: View | null = null;
  for (const b of [first, mix, count]) b.type = "button";
  mix.append(mixName, el("span", "tq-chev"));
  count.append(countName, el("span", "tq-chev"));
  track.setAttribute("aria-hidden", "true");
  track.append(done);
  now.append(ground.node, job, time, full, track);
  const mixes = mixList(ctx, drafts, mix, { edit: open, place: (panel) => { beside(panel, node, 0); }, className: "tq-up" });
  const queue = drop(count, "tq-up tq-queue", upward(node));
  next.leaving = () => { if (queue.popup.open) { queue.popup.shut(); count.focus(); } };
  node.append(now, first, mixes.node, queue.node, mixes.said);
  // large text and a long time make it higher, and what stands over it makes room
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => { if (node.offsetHeight) document.documentElement.style.setProperty("--foot-h", `${node.offsetHeight}px`); }).observe(node);
  first.addEventListener("click", () => { open(owner, ""); });

  function draw(view: View): void {
    shown = view;
    const says = daySays(ctx, drafts, view), part = says !== null && partOpen(view, "mix");
    const queued = waitingIn(view), there = nextStands(view);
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
    countName.dataset["room"] = `${ctx.word("heading/queue")} ${"0".repeat(String(queued).length)}`;   // its width holds as the first entry comes and the last goes
    count.disabled = bareNext(view);
    mixes.draw(view, owner);
    if (mix.hidden) mixes.shut();
    mix.classList.toggle("glow", Boolean(says?.stopped));
    mix.classList.toggle("stopped", Boolean(says?.stopped) && rule === undefined);
    if (next.node.parentNode !== queue.panel) queue.panel.append(next.node);
    queue.panel.setAttribute("aria-label", ctx.word("heading/queue"));
    if (count.disabled) queue.popup.shut();
    else queue.popup.follow();
    drawJob(view, says);
  }

  function drawJob(view: View, says: DaySays | null): void {
    const on = doing(view, ctx.now());
    // a job under way is what the strip says; the stop text stands at the top already
    const stands = says?.stands === true;
    const hurt = hurtNow(ctx, view, "player"), one = hurt === null ? hasHands(view) : undefined;
    sayWords(job, hurt !== null ? hurt : stands ? says.idle : (!on && says?.stopped) || (!one && says?.over) || on?.card.name || says?.idle || ctx.word("your_day"));
    job.classList.toggle("idle-said", stands && hurt === null);
    job.classList.toggle("hurt-until", hurt !== null);
    now.className = `th-now ${(hurt === null && on?.hue) || ""}${one ? " in-hand" : ""}`;
    ground.node.hidden = !one;
    if (one) ground.draw(one, view);
    setText(time, one ? handsText(ctx, one) : "");
    time.hidden = time.textContent === "";
    const waste = firstFull(view);
    setText(full, waste ? ctx.word("store_full", { item: waste.name }) : "");
    full.hidden = !waste;
    done.style.width = `${hurt === null ? (on?.done ?? 0) * 100 : 0}%`;
  }

  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) draw(shown);
  };
  window.setTimeout(tick, TICK_MS);
  return { node, draw, openNext: (card) => { queue.popup.show(); next.bring(card); } };
}
