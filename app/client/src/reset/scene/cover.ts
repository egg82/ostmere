// Where a picture sits in a box that it covers, with `focus` as near the middle as its edges allow. Pure.
export interface Placed {
  scale: number;
  left: number;
  top: number;
}

export function cover(box: readonly [number, number], art: readonly [number, number], focus: readonly [number, number]): Placed {
  const scale = Math.max(box[0] / art[0], box[1] / art[1]);
  const at = (room: number, size: number, focused: number): number => Math.min(0, Math.max(room - size * scale, room / 2 - focused * scale));
  return { scale, left: at(box[0], art[0], focus[0]), top: at(box[1], art[1], focus[1]) };
}
