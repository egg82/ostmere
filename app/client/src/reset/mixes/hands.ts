// A phone's hands, by the thumb (SC78): one slim row over the tabs with what is being done, its bar and the mix's name. A tap on the
// row opens the mix, and the name is the list of mixes, where another can be put to work.
import { el, setText } from "../../ui/dom";
import { partOpen } from "../shell/parts";
import { picker } from "../shell/pick/picker";
import type { ScreenContext, View } from "../shell/screen";
import { endsOf, leftText, runOf, type Card } from "../work/facts";
import type { Drafts } from "./drafts";
import { daySays } from "./says";

const TICK_MS = 1000;

/** The job that the hands are on and that ends first: a tapped one has them all, and a mix's go on side by side. */
function doing(view: View): { card: Card; ends: number } | null {
  const tapped = view.cards.find((c) => runOf(view, c));
  const mix = view.mixes.find((m) => m.mix === view.days[0]?.running);
  const mine = tapped ? [tapped] : view.cards.filter((c) => mix?.parts.some((p) => "card" in p && p.card === c.card));
  return mine.flatMap((card) => { const ends = endsOf(view, card); return ends === null ? [] : [{ card, ends }]; }).sort((a, b) => a.ends - b.ends)[0] ?? null;
}

/** The player's mixes: picking one puts it to work, and "New mix", which is last, asks `open` for a new one, "". */
export function mixList(ctx: ScreenContext, className: string, open: (mix: string) => void): { node: HTMLElement; button: HTMLButtonElement; draw(view: View): void } {
  let shown: View | null = null;
  const pick = picker(className, (mix) => {
    const view = shown!;
    if (mix === "") { draw(view); open(mix); return; }
    void ctx.actions.act({ kind: "run_mix", owner: view.days[0]!.owner, mix }).catch(() => "no answer").then((refused) => { if (refused) draw(shown!); });
  });
  function draw(view: View): void {
    shown = view;
    pick.button.hidden = view.mixes.length === 0;
    if (pick.button.hidden) return;
    pick.draw(ctx.word("heading/which_mix"), [...view.mixes.map((m) => ({ id: m.mix, text: m.name })), { id: "", text: ctx.word("new_mix") }], view.days[0]?.active ?? "none");
  }
  return { node: pick.node, button: pick.button, draw };
}

export function handsRow(ctx: ScreenContext, drafts: Drafts, open: (owner: string, mix?: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("div", "hands-row"), now = el("button", "to-day hands-now");
  const job = el("span", "hands-job"), left = el("span", "hands-left"), idle = el("span", "hands-idle"), track = el("span", "hands-track"), done = el("span", "hands-done");
  let owner = "", shown: View | null = null;
  const pick = mixList(ctx, "hands-pick", (mix) => { open(owner, mix); });
  now.type = "button";
  track.setAttribute("aria-hidden", "true");
  track.append(done);
  now.append(job, " ", left, " ", idle, track);
  node.append(now, pick.node);
  now.addEventListener("click", () => { open(owner); });

  function draw(view: View): void {
    shown = view;
    const says = daySays(ctx, drafts, view);
    node.hidden = !says || !partOpen(view, "mix");
    if (!says) return;
    owner = says.owner;
    const first = says.mix === null;
    now.classList.toggle("first", first);
    pick.draw(view);
    setText(idle, first ? "" : says.idle);
    idle.hidden = idle.textContent === "";
    drawJob(view, first, says.stopped || says.over, says.idle, says.full);
  }

  function drawJob(view: View, first: boolean, wrong: string, idling: string, full: string): void {
    const on = doing(view), togo = on ? Math.max(0, on.ends - ctx.now()) : 0;
    setText(job, first ? ctx.word("new_mix") : wrong || (on?.card.name ?? ctx.word("your_day")));
    const rest = full ? ctx.word("store_full", { item: full }) : on ? leftText(ctx, togo) : "";
    setText(left, first || wrong || idling ? "" : rest);
    done.style.transform = `scaleX(${on && on.card.work > 0 ? 1 - Math.min(1, togo / on.card.work) : 0})`;
  }

  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) draw(shown);
  };
  window.setTimeout(tick, TICK_MS);
  return { node, draw };
}
