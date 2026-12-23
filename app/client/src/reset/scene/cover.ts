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
