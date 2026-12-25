// Where a lesson's box goes (SC53): beside its thing on a side that has room, inside the screen, over nothing that can be tapped.
// The page is never moved.
export interface Box { readonly left: number; readonly top: number; readonly width: number; readonly height: number }
export interface Spot { readonly left: number; readonly top: number }

const GAP = 6;
const STEP = 8;

export const over = (a: Box, b: Box): boolean =>
  a.left < b.left + b.width && b.left < a.left + a.width && a.top < b.top + b.height && b.top < a.top + a.height;

const within = (n: number, low: number, high: number): number => Math.min(Math.max(n, low), Math.max(low, high));

/** How far apart two boxes are: 0 where they touch. */
const apart = (a: Box, b: Box): number => Math.hypot(
  Math.max(0, b.left - a.left - a.width, a.left - b.left - b.width), Math.max(0, b.top - a.top - a.height, a.top - b.top - b.height));

/** The spot for a box of this size, or null where no side of its thing holds it. `taken` is what it may not cover. `anywhere`: the page
 *  has no strip to lie over instead, so the nearest gap will do. */
export function placeBy(thing: Box, size: { width: number; height: number }, screen: Box, taken: readonly Box[], anywhere = false): Spot | null {
  const { width, height } = size;
  const right = screen.left + screen.width - width, bottom = screen.top + screen.height - height;
  const free = (left: number, top: number): boolean => {
    const box = { left, top, width, height };
    return left >= screen.left && top >= screen.top && left <= right && top <= bottom && !over(box, thing) && !taken.some((t) => over(box, t));
  };
  const along = within(thing.left, screen.left, right), down = within(thing.top, screen.top, bottom);
  const sides: Spot[] = [
    { left: along, top: thing.top + thing.height + GAP }, { left: along, top: thing.top - height - GAP },
    { left: thing.left + thing.width + GAP, top: down }, { left: thing.left - width - GAP, top: down },
  ];
  const side = sides.find((s) => free(s.left, s.top));
  if (side || !anywhere) return side ?? null;
  let best: Spot | null = null, near = Infinity;
  for (let top = screen.top; top <= bottom; top += STEP) {
    for (let left = screen.left; left <= right; left += STEP) {
      const far = apart({ left, top, width, height }, thing);
      if (far < near && free(left, top)) { best = { left, top }; near = far; }
    }
  }
  return best;
}
