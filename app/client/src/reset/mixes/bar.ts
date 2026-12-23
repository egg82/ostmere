// The player's day as one length: what is spoken for, and under it the mix, both against the same end of the day.
import { el, keyed } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { dayLines, percent, spans } from "./facts";
import { WHOLE, type Part } from "./shares";

const HUES = 6;
export const hueOf = (order: number): string => `hue-${order % HUES}`;

export interface BarShown { view: View; bar: View["bar"] | null; parts: readonly Part[]; chosen: string | null }

export function dayBar(ctx: ScreenContext): { node: HTMLElement; draw(shown: BarShown): void } {
  const node = el("section", "mix-day");
  const tracks = el("div", "day-tracks");
  const claims = el("div", "claim-track");
  const mix = el("div", "mix-track");
  const end = el("div", "day-end");
  const words = el("div", "day-words");
  let made = new Map<string, { node: HTMLElement }>();
  for (const drawing of [claims, mix, end]) drawing.setAttribute("aria-hidden", "true");
  tracks.append(claims, mix, end);
  node.append(tracks, words);

  function draw({ bar, parts, chosen }: BarShown): void {
    const day = bar ? dayLines(ctx, bar) : null;
    const length = Math.max(WHOLE, day?.claimed ?? 0);
    const wide = (share: number): string => `${(share / length) * 100}%`;
    claims.hidden = !day || day.claimed === 0;
    claims.replaceChildren(...(day?.claims ?? []).map((c) => {
      const seg = el("div", `claim${c.fails ? " fails" : ""}`);
      seg.style.width = wide(c.share);
      return seg;
    }));
    const lie = spans(parts);
    made = keyed(mix, lie.parts, (s) => s.key, made, () => ({ node: el("div") }));
    for (const s of lie.parts) {
      const seg = made.get(s.key)!.node;
      seg.className = `mix-seg ${hueOf(s.order)}${s.key === chosen ? " chosen" : ""}`;
      seg.style.left = wide(s.from);
      seg.style.width = wide(s.share);
    }
    mix.style.width = wide(WHOLE);
    end.style.left = wide(WHOLE);
    end.hidden = !day?.over;
    words.replaceChildren(...(day?.words ?? []).map((w, i) => el("p", day?.over && i === 1 ? "day-over" : "", w)),
      el("p", "heard-only", `${ctx.word("idle")} ${percent(lie.idle)}%`));
    words.hidden = false;
  }
  return { node, draw };
}
