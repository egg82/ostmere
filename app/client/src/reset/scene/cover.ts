// Where a picture sits in a box that it covers, with `focus` as near the middle as its edges allow. Pure.
export interface Placed {
  scale: number;
  left: number;
  top: number;
}

/** The widest part of a town that today's page fits into its width (art pixels). A wider picture is looked about in. */
const WIDEST = 768;

/** The least scale at which a box this wide shows as much across as today's page does. Never above the art's own pixels. */
export const least = (width: number, art: readonly [number, number]): number => Math.max(Math.min(1, width / WIDEST), width / art[0]);

/** An early town is seen whole, and a later one a part at a time. */
export const isWhole = (art: readonly [number, number]): boolean => art[0] <= WIDEST;

/** The scale of a town in a box that is this wide, and at most this high. */
export const scaleIn = (box: readonly [number, number], art: readonly [number, number]): number =>
  isWhole(art) ? Math.min(least(box[0], art), box[1] / art[1]) : least(box[0], art);

export function cover(box: readonly [number, number], art: readonly [number, number], focus: readonly [number, number]): Placed {
  const scale = Math.max(box[0] / art[0], box[1] / art[1]);
  const at = (room: number, size: number, focused: number): number => Math.min(0, Math.max(room - size * scale, room / 2 - focused * scale));
  return { scale, left: at(box[0], art[0], focus[0]), top: at(box[1], art[1], focus[1]) };
}

export interface Foot { x: number; y: number }
/** Between two markers, and between one and an edge. */
const APART = 2;

/** Where each marker of this size stands, by the middle of its foot, so that all of it is inside what shows. One that had to
    be pushed in steps along its edge, clear of those that stand there already. */
export function heldIn(feet: readonly Foot[], size: { w: number; h: number }, shows: { l: number; t: number; r: number; b: number }): Foot[] {
  const { w, h } = size, l = shows.l + APART, t = shows.t + APART, r = shows.r - APART, b = shows.b - APART;   // the marker's ring too
  const clamp = (value: number, from: number, to: number): number => Math.max(from, Math.min(to, value));
  const spots = feet.map((f) => ({ x: clamp(f.x, l + w / 2, r - w / 2), y: clamp(f.y, t + h, b) }));
  const pushed = (i: number): boolean => spots[i]!.x !== feet[i]!.x || spots[i]!.y !== feet[i]!.y;
  const placed = spots.filter((_, i) => !pushed(i));
  return spots.map((spot, i) => {
    if (!pushed(i)) return spot;
    const clear = (p: Foot): boolean => placed.every((q) => Math.abs(p.x - q.x) >= w || Math.abs(p.y - q.y) >= h);
    const down = spot.x !== feet[i]!.x;   // at a side it steps up and down, else to the sides
    const steps = feet.flatMap((_, k) => [k + 1, -k - 1].map((n) => down
      ? { x: spot.x, y: clamp(spot.y + n * (h + APART), t + h, b) }
      : { x: clamp(spot.x + n * (w + APART), l + w / 2, r - w / 2), y: spot.y }));
    const free = [spot, ...steps].find(clear) ?? spot;
    placed.push(free);
    return free;
  });
}
