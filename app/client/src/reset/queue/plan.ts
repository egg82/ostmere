// "Next mix" at the foot of "Next": a mix picked, then what it could be ended by and when each lands, as the server foretells it run
// from now; the goal picked puts it at the queue's end. It is there from the second mix on, and needs no queue to be up.
import type { Wire } from "../../api/reset";
import { el, setText, tapFeedback } from "../../ui/dom";
import { span } from "../shell/clock";
import { whyNot } from "../shell/refusal";
import type { ScreenContext, View } from "../shell/screen";
import { wishes } from "../shell/turn/wishes";
import { Forecast } from "../mixes/forecast";
import { offers } from "../mixes/shares";
import { Doing } from "../work/doing";
import { entryOf, goalWords, setQueue, untilOf } from "./entries";

const queueable = (view: View) => view.mixes.filter((m) => m.retired === null && offers(view, view.days[0]!, m));

/** Whether a mix could be added to the queue: from the second mix on. */
export const canPlan = (view: View): boolean => queueable(view).length > 1;

/** Nothing in Next's list and no mix to put at its end: there is nothing to open. */
export const bareNext = (view: View): boolean => view.queued.length === 0 && !canPlan(view);
/** From when anything can wait (SC75): Next's line on a wide page, its row among the rules and the phone's button stand by this. */
export const nextStands = (view: View): boolean => !bareNext(view) || view.cards.some((c) => c.queue_as !== null);

type Landing = Wire["Preview"]["goals"][number];
const MARKS = { 2500: "mark_quarter", 5000: "mark_half", 7500: "mark_three_quarters", 10000: "full" } as const;

export function queuePlan(ctx: ScreenContext): { node: HTMLElement; draw(view: View, mine?: boolean): void } {
  const node = el("section", "plan");
  const body = el("div", "plan-body");
  let view: View | null = null;
  let own = true;
  /** Null: the button is up. An empty mix: the mixes are. */
  let step: { mix: string } | null = null;
  let drawn = "";
  const doing = new Doing(ctx, () => { body.setAttribute("aria-busy", String(doing.busy)); });
  const wish = wishes(ctx.actions, doing);
  const forecast: Forecast = new Forecast(ctx.actions, () => { redraw(); });
  node.append(body, doing.said);

  const go = (to: typeof step): void => {
    tapFeedback();
    step = to;
    forecast.try(to && to.mix ? [{ kind: "run_mix", owner: "player", mix: to.mix }] : null);
    redraw();
    focusFirst(to ? ".plan-mix" : ".plan-open");
  };

  /** The first of those there, or else the way out; the page stays where it is. */
  function focusFirst(selector: string): void {
    (body.querySelector<HTMLElement>(selector) ?? body.querySelector<HTMLElement>(".plan-close"))?.focus({ preventScroll: true });
  }

  const pick = (mix: string, goal: Landing): void => {
    go(null);
    wish((now) => setQueue([...now.queued.map(entryOf), { kind: "mix", mix, until: untilOf(goal.until) }]));
  };

  function redraw(): void {
    if (!view) return;
    const mixes = queueable(view);
    node.hidden = !own || !canPlan(view);
    if (node.hidden) {
      step = null;
      drawn = "";
      return;
    }
    const mix = mixes.find((m) => m.mix === step?.mix);
    if (step?.mix && !mix) step = null;
    const goals = mix ? forecast.after?.goals ?? [] : [];
    const times = goals.map((g) => span(g.lands_at - ctx.now()));
    const refused = mix && forecast.refused ? whyNot(ctx, forecast.refused) : "";
    const what = JSON.stringify([step, mixes.map((m) => [m.mix, m.name]), goals.map((g) => g.until), refused]);
    if (what === drawn) {
      const timed = times.filter((_, i) => goals[i]!.until.kind !== "share");
      body.querySelectorAll(".plan-time").forEach((n, i) => { setText(n, timed[i]!); });
      return;
    }
    drawn = what;
    if (step === null) {
      body.replaceChildren(button("quiet-button plan-open", ctx.word("queue_plan"), () => { go({ mix: "" }); }));
      return;
    }
    const head = el("div", "plan-head");
    const close = button("quiet-button plan-close", "✕", () => { go(null); });
    close.setAttribute("aria-label", ctx.word("close"));
    head.append(el("h3", "plan-title", mix ? ctx.word("stint_which", { mix: mix.name }) : ctx.word("queue_plan")), close);
    const rows = mix
      ? [...goalRows(ctx, goals, times, (g) => { pick(mix.mix, g); }), ...(refused ? [el("p", "refused", refused)] : [])]
      : [el("p", "plan-sub", ctx.word("stint_run")), ...mixes.map((m) => button("quiet-button plan-mix", m.name, () => { go({ mix: m.mix }); }))];
    const held = body.contains(document.activeElement);
    body.replaceChildren(head, ...rows);
    if (held) focusFirst(mix ? ".plan-goal, .plan-share" : ".plan-mix");
  }

  return {
    node,
    draw: (next, mine = true) => {
      view = next;
      own = mine;
      doing.draw(next);
      redraw();
    },
  };
}

function button(className: string, text: string, press: () => void): HTMLButtonElement {
  const b = el("button", className, text);
  b.type = "button";
  b.addEventListener("click", press);
  return b;
}

/** The goals in the wire's order: a store's shares make one row of marks under its level, which names the store; a store
 * with shares alone is named in the row. */
function goalRows(ctx: ScreenContext, goals: readonly Landing[], times: readonly string[], pick: (goal: Landing) => void): HTMLElement[] {
  const rows: HTMLElement[] = [];
  const shares = new Map<string, HTMLElement>();
  const levelled = new Set<string>();
  goals.forEach((goal, at) => {
    const { until } = goal;
    if (until.kind !== "share") {
      if (until.kind === "store") levelled.add(until.store);
      const b = button("quiet-button plan-goal", "", () => { pick(goal); });
      b.append(el("span", "plan-goal-name", goalWords(ctx, until)), " ", el("span", "plan-time", times[at]!));
      rows.push(b);
      return;
    }
    let row = shares.get(until.store);
    if (!row) {
      row = el("div", "plan-shares");
      row.append(levelled.has(until.store) ? el("span", "plan-or", ctx.word("stint_or_until")) : el("span", "plan-or named", until.name));
      shares.set(until.store, row);
      rows.push(row);
    }
    const mark = button("quiet-button plan-share", ctx.word(MARKS[until.share as keyof typeof MARKS]), () => { pick(goal); });
    mark.setAttribute("aria-label", goalWords(ctx, until));
    row.append(mark);
  });
  return rows;
}
