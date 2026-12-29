// What a picture's things are laid with, from the back: the ground, the light in it, all that stands, what lies over that, what burns, the light over it all.
import type { Wire } from "../../api/reset";

export type Layer = Wire["Piece"]["layer"];
const LAYERS: readonly Layer[] = ["ground", "ground_light", "standing", "cover", "flame", "light"];

/** In the order they are drawn: by layer, then by the foot, or as they come for what lies flat. People have no layer, and stand. */
export function ordered<T extends { y: number; layer?: Layer | undefined }>(things: readonly T[]): T[] {
  const flat = (thing: T): boolean => thing.layer === "ground" || thing.layer === "laid";
  const depth = (thing: T): number => flat(thing) ? 0 : LAYERS.indexOf(thing.layer ?? "standing");
  return [...things].sort((a, b) => depth(a) - depth(b) || (flat(a) ? 0 : a.y - b.y));
}
