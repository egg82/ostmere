// Where each drawing's file is. The files are on the assets volume, never in the bundle; one that is missing is left out of
// the picture. A fixture hands the page an Art of its own.
export interface Art {
  /** What a picture stands on. */
  drawing(id: string): string;
  piece(id: string, state: string): string;
  /** A drawing in the book, which names no state. */
  sketch(id: string): string;
  figure(sprite: string, pose: string): string;
  face(id: string): string;
}

const BASE = "/assets/art/";

export const servedArt: Art = {
  drawing: (id) => `${BASE}drawings/${id}.png`,
  piece: (id, state) => `${BASE}pieces/${id}/${state}.png`,
  sketch: (id) => `${BASE}pieces/${id}.png`,
  figure: (sprite, pose) => `${BASE}pieces/${sprite}/${pose}.png`,
  face: (id) => `${BASE}faces/${id}.png`,
};
