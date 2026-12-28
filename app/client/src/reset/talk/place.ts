// Where a lesson's box goes (SC53), apart from the page: beside its thing, whole and inside the screen, never over what is `never` to
// be covered. On empty ground, else on a group's heading, else on what can't be pressed now; where none of these has room it waits,
// and one that has waited a visit comes over what can, as few as may be. By a tab's mark it is right by the mark or not at all,
// but for beside it past a bar (the goal, 1001).
export interface Box { readonly left: number; readonly top: number; readonly width: number; readonly height: number }
export type Side = "under" | "over" | "right" | "left";
export interface Spot { readonly left: number; readonly top: number; readonly side: Side }
interface Size { readonly width: number; readonly height: number }
/** What the box is placed among. `ready` are those of `taps` that can be pressed now. `headings` are the groups'. */
export interface Round { readonly screen: Box; readonly never: readonly Box[]; readonly taps: readonly Box[]; readonly ready?: readonly Box[]; readonly headings?: readonly Box[];
  /** What there is to read. Given where the thing is a tab's mark, and then the box stands by it alone. */ readonly read?: readonly Box[] }

const GAP = 10;
const SIDES: readonly Side[] = ["under", "over", "right", "left"];
/** How near a corner of the box its pointer comes. */
const CORNER = 14;

export const over = (a: Box, b: Box): boolean =>
  a.left < b.left + b.width && b.left < a.left + a.width && a.top < b.top + b.height && b.top < a.top + a.height;

const within = (n: number, low: number, high: number): number => Math.min(Math.max(n, low), Math.max(low, high));

export const may = (box: Box, thing: Box, { screen, never }: Round): boolean =>
  box.left >= screen.left && box.top >= screen.top && box.left + box.width <= screen.left + screen.width
  && box.top + box.height <= screen.top + screen.height && (thing.height === 0 || !over(box, thing)) && !never.some((n) => over(box, n));

/** Under or over the thing, and past any of these that lies there. */
function past(box: Box, down: boolean, never: readonly Box[]): Box {
  for (let at = box; ;) {
    const bar = never.find((n) => over(at, n));
    if (!bar) return at;
    at = { ...at, top: down ? bar.top + bar.height + GAP : bar.top - at.height - GAP };
  }
}

/** How tall a box this wide may be beside this thing. `most`: the tallest stretch between what is never covered, less the thing where
 *  it lies in one. `here`: the most under or over the thing where it now stands. */
export function roomFor(thing: Box, width: number, { screen, never }: Round): { most: number; here: number } {
  const left = within(thing.left + (thing.width - width) / 2, screen.left, screen.left + screen.width - width), end = screen.top + screen.height;
  const bars = never.filter((n) => n.left < left + width && left < n.left + n.width).sort((a, b) => a.top - b.top);
  let from = screen.top, most = 0, here = 0;
  for (const bar of [...bars, { top: end, height: 0 }]) {
    const to = Math.min(bar.top, end), foot = thing.top + thing.height;
    const on = thing.height > 0 && thing.top < to && from < foot;
    most = Math.max(most, to - from - (on ? thing.height + GAP : 0));
    here = Math.max(here, thing.height > 0 ? Math.max(to - Math.max(from, foot + GAP), Math.min(to, thing.top - GAP) - from) : to - from);
    from = Math.max(from, bar.top + bar.height + GAP);   // past a bar it stands a gap off
  }
  return { most, here };
}

/** The best spot for a box of this size and its cost: how many things to tap it covers, of those alike how many headings, and more
 *  than all of the things to tap where it stands past a bar and not right beside the thing. A place over what can be pressed is for
 *  one that has `waited` alone, and costs more than any that leaves it all clear. Null: no side has a place, and the note waits. */
export function placeBy(thing: Box, size: Size, round: Round, sides: readonly Side[] = SIDES, waited = false): { spot: Spot; cost: number } | null {
  const dearer = (got: ReturnType<typeof bestBy>, by: number): ReturnType<typeof bestBy> => got && { spot: got.spot, cost: got.cost + by * (round.taps.length + 1) };
  if (round.read) {
    const under = [...round.taps, ...(round.headings ?? []), ...round.read];
    const by = (fit: (box: Box) => boolean): ReturnType<typeof bestBy> =>
      bestBy(thing, size, { ...round, ready: [] }, sides, false, (box, side) => rightBy(box, side, thing, round.never) && fit(box));
    return by((box) => !under.some((u) => over(box, u))) ?? (waited ? dearer(by(() => true), 2) : null);
  }
  const clear = bestBy(thing, size, round, sides);
  if (clear) return clear;
  return dearer(bestBy(thing, size, round, sides, true), 2)
    ?? (waited ? dearer(bestBy(thing, size, { ...round, ready: [] }, sides, true), 4) : null);
}

/** What holds a tab's mark is its own row of tabs, not a bar between. */
const holds = (bar: Box, thing: Box): boolean => bar.left <= thing.left && bar.left + bar.width >= thing.left + thing.width
  && bar.top <= thing.top && bar.top + bar.height >= thing.top + thing.height;

/** Beside the thing, or under or over it with nothing but bars between, each a gap off the next. */
function rightBy(box: Box, side: Side, thing: Box, never: readonly Box[]): boolean {
  if (side === "left" || side === "right") return true;
  const up = side === "over", across = never.filter((n) => !holds(n, thing) && n.left < box.left + box.width && box.left < n.left + n.width);
  let edge = up ? thing.top : thing.top + thing.height;
  for (const bar of across.sort((a, b) => (up ? b.top - a.top : a.top - b.top))) {
    const end = bar.top + bar.height;
    if (up ? bar.top < edge && end >= edge - GAP - 1 : end > edge && bar.top <= edge + GAP + 1) edge = up ? bar.top : end;
  }
  return (up ? edge - box.top - box.height : box.top - edge) <= GAP + 1;
}

/** Under or over, it goes past what of `ready` can be tapped now, and no side of it lies on that. `held`: one that runs off the
 *  screen is drawn back into it, below any bar it then lies on. */
function bestBy(thing: Box, size: Size, round: Round, sides: readonly Side[], held = false, fit: (box: Box, side: Side) => boolean = () => true): { spot: Spot; cost: number } | null {
  const { screen, never, taps, ready = [], headings = [] } = round, { width, height } = size;
  const off = ready.filter((r) => !over(r, thing)), bars = [...never, ...off];
  const right = screen.left + screen.width - width, bottom = screen.top + screen.height - height;
  const lefts = [thing.left, thing.left + (thing.width - width) / 2, thing.left + thing.width - width].map((n) => within(n, screen.left, right));
  const down = within(thing.top, screen.top, bottom);
  const back = (box: Box): Box => (held ? past({ ...box, top: within(box.top, screen.top, bottom) }, true, never) : box);
  const at: Record<Side, () => Box[]> = {
    under: () => lefts.map((left) => back(past({ left, top: thing.top + thing.height + GAP, width, height }, true, bars))),
    over: () => lefts.map((left) => back(past({ left, top: thing.top - height - GAP, width, height }, false, bars))),
    right: () => [beside({ left: thing.left + thing.width + GAP, top: down, width, height })],
    left: () => [beside({ left: thing.left - width - GAP, top: down, width, height })],
  };
  // by a tab's mark it goes down past a bar that lies beside the mark, but not past what holds the mark, its row of tabs
  const beside = (box: Box): Box => (round.read && !never.some((n) => holds(n, thing) && over(box, n)) ? past(box, true, never) : box);
  const gap = (box: Box): number => Math.max(box.top - thing.top - thing.height, thing.top - box.top - height);
  let best: { spot: Spot; cost: number } | null = null;
  for (const side of sides) {
    for (const box of at[side]()) {
      const covers = (of: readonly Box[]): number => of.filter((t) => over(box, t)).length;
      const cost = covers(taps) + covers(headings) / (headings.length + 1) + (gap(box) > GAP + 1 ? taps.length + 1 : 0);
      if (may(box, thing, round) && !off.some((r) => over(box, r)) && fit(box, side) && (!best || cost < best.cost)) best = { spot: { left: box.left, top: box.top, side }, cost };
    }
  }
  return best;
}

/** The edge of `seen` that a thing off the screen lies beyond, as a thing with no height. */
export const edgeOf = (thing: Box, seen: Box, beyond: "above" | "below"): Box => ({
  left: within(thing.left, seen.left, seen.left + seen.width - thing.width), width: Math.min(thing.width, seen.width),
  top: beyond === "above" ? seen.top : seen.top + seen.height, height: 0,
});

/** Whether a pointer on the box's side still meets the thing: one beside it that has gone down past a bar may not. */
export function meets(spot: Spot, size: Size, thing: Box): boolean {
  if (spot.side === "under" || spot.side === "over") return true;
  const at = spot.top + pointAt(spot, size, thing);
  return at >= thing.top && at <= thing.top + thing.height;
}

/** How far along the box's side its pointer stands, so that it points at the thing. */
export function pointAt(spot: Spot, size: Size, thing: Box): number {
  return spot.side === "under" || spot.side === "over"
    ? within(thing.left + thing.width / 2 - spot.left, CORNER, size.width - CORNER)
    : within(thing.top + thing.height / 2 - spot.top, CORNER, size.height - CORNER);
}
