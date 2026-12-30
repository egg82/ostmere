// The stylesheet's long animations, moved by the clock (beat.ts). One left to the browser is composed at every refresh of the screen,
// 120 times a second on a fast one, whatever its picture does. So the stylesheet holds each `paused`, and this moves it on.
import { join } from "./beat";

const drawn = new WeakMap<Element, number>();

/** `node` was drawn now. What moves it goes on from here, however often its page is put away and shown: a node that is shown again has
 *  new animations. */
export function drawnNow(node: Element): void { drawn.set(node, performance.now()); }

/** How long a bar takes over one pixel of the screen, or null for what has a new picture at each beat. */
function pixelMs(animation: Animation, effect: KeyframeEffect): number | null {
  if ((animation as CSSAnimation).animationName !== "card-fill" || !effect.target) return null;
  const from = Number(getComputedStyle(effect.target).getPropertyValue("--from")) || 0;
  const pixels = (effect.target.parentElement?.clientWidth ?? 0) * window.devicePixelRatio * (1 - from);
  return pixels > 0 ? Number(effect.getComputedTiming().duration) / pixels : null;
}

/** Moves every paused animation that has something new. */
export function mover(all: () => Animation[]): (now: number) => number | null {
  const known = new WeakMap<Animation, { from: number; due: number }>();
  return (now) => {
    let next: number | null = null;
    for (const animation of all()) {
      const { effect } = animation;
      if (animation.playState !== "paused" || !(effect instanceof KeyframeEffect)) continue;
      const mine = known.get(animation) ?? { from: effect.target && drawn.get(effect.target) || now, due: 0 };
      known.set(animation, mine);
      if (mine.due <= now) {
        const at = now - mine.from, ms = pixelMs(animation, effect);
        animation.currentTime = at;
        mine.due = at >= Number(effect.getComputedTiming().endTime) ? Infinity : ms === null ? 0 : now + ms;
      }
      next = Math.min(next ?? Infinity, mine.due);
    }
    return next;
  };
}

export function moveEndless(page: Document): void {
  const move = mover(() => page.getAnimations());
  page.addEventListener("animationstart", () => { move(performance.now()); join(move); });   // at once: a page shown again would have its bars at their start until the next beat
}
