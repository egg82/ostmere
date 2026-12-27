// The player's day as one length: what is spoken for, and under it the mix, both against the same end of the day. On a wide page the
// borders in the mix can be dragged as well; a phone has none (css/mixes.css). A tap on a job's part opens its row. The rows do all of it without.
import { el, keyed } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { dayLines, idlePercent, spans, type idleIn } from "./facts";
import { PERCENT, WHOLE, type Part } from "./shares";

export const HUES = 6;
export const hueOf = (order: number): string => `hue-${order % HUES}`;

export interface BarShown { view: View; bar: View["bar"] | null; parts: readonly Part[]; chosen: string | null; idle: ReturnType<typeof idleIn>; still: readonly boolean[]; /** `townIdle`. */ town: number | null }

/** `drag` gets which border, and where to in basis points of the day; `going` says that this drag has changed something already. True: it did now. */
export function dayBar(ctx: ScreenContext, drag: (border: number, to: number, going: boolean) => boolean, pick: (order: number) => void): { node: HTMLElement; draw(shown: BarShown): void } {
  const node = el("section", "mix-day");
  const tracks = el("div", "day-tracks");
  const claims = el("div", "claim-track");
  const mix = el("div", "mix-track");
  const segs = el("div", "mix-segs");
  const grips = el("div", "mix-grips");
  const end = el("div", "day-end");
  const words = el("div", "day-words");
  let made = new Map<string, { node: HTMLElement }>(), held = new Map<string, { node: HTMLElement }>();
  for (const drawing of [claims, mix, grips, end]) drawing.setAttribute("aria-hidden", "true");
  mix.append(segs, grips);
  tracks.append(claims, mix, end);
  let lie: ReturnType<typeof spans> = [];
  tracks.addEventListener("click", (e) => {
    const { left, width } = mix.getBoundingClientRect(), at = ((e.clientX - left) / width) * WHOLE;
    const on = lie.find((s) => at >= s.from && at < s.from + s.share);
    if (on) pick(on.order);
  });
  node.append(tracks, words);

  function grip(border: number): { node: HTMLElement } {
    const node = el("div", "mix-grip");
    let down = false, going = false;
    node.addEventListener("pointerdown", (e) => { e.preventDefault(); node.setPointerCapture(e.pointerId); down = true; going = false; });
    node.addEventListener("pointermove", (e) => {
      if (!down) return;
      const { left, width } = mix.getBoundingClientRect();
      going = drag(border, Math.round(((e.clientX - left) / width) * WHOLE / PERCENT) * PERCENT, going) || going;
    });
    for (const end of ["pointerup", "pointercancel"] as const) node.addEventListener(end, () => { down = false; });
    node.addEventListener("click", (e) => { if (going) e.stopPropagation(); });
    return { node };
  }

  function draw({ bar, parts, chosen, idle, still, town }: BarShown): void {
    const day = bar ? dayLines(ctx, bar) : null;
    const length = Math.max(WHOLE, day?.claimed ?? 0);
    const wide = (share: number): string => `${(share / length) * 100}%`;
    claims.hidden = !day || day.claimed === 0;
    claims.replaceChildren(...(day?.claims ?? []).map((c) => {
      const seg = el("div", `claim${c.fails ? " fails" : ""}`);
      seg.style.width = wide(c.share);
      return seg;
    }));
    lie = spans(parts);
    made = keyed(segs, lie, (s) => s.key, made, () => ({ node: el("div") }));
    for (const s of lie) {
      const seg = made.get(s.key)!.node;
      seg.className = `mix-seg ${hueOf(s.order)}${s.key === chosen ? " chosen" : ""}${idle.empty[s.order] || still[s.order] ? " faded" : ""}`;
      seg.style.left = wide(s.from);
      seg.style.width = wide(s.share);
    }
    held = keyed(grips, lie, (s) => String(s.order), held, (s) => grip(s.order));
    for (const s of lie) held.get(String(s.order))!.node.style.left = `${((s.from + s.share) / WHOLE) * 100}%`;
    mix.style.width = wide(WHOLE);
    end.style.left = wide(WHOLE);
    end.hidden = !day?.over;
    words.replaceChildren(...(day?.words ?? []).map((w) => el("p", w.over ? "day-over" : "", w.text)),
      // on a town mix what isn't set is the open work, and only what nothing set can take is idle (SC41)
      el("p", "heard-only", `${ctx.word(town === null ? "idle" : "town_open")} ${idlePercent(parts, idle)}%`),
      ...(town ? [el("p", "heard-only", `${ctx.word("idle")} ${town}%`)] : []));
    words.hidden = false;
  }
  return { node, draw };
}
