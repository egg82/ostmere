// A flame lies over the night's wash, and so over all that stands. Whatever stands in front of it is cut out of it with a mask made
// of their own pictures. A browser that can't read such a mask leaves it out, and shows the flame whole.
import type { Layer } from "./layers";

interface Size { w: number; h: number }

/** A thing as it is drawn: `id` is its piece or its person's sprite, and its foot is at x, y. */
export interface Stood { id: string; x: number; y: number; layer: Layer | undefined; frames: readonly HTMLImageElement[] }

const covers = ({ layer }: Stood): boolean => layer === undefined || layer === "ground" || layer === "standing" || layer === "cover";

export class Masks {
  private moving: (() => void)[] = [];
  /** By a picture's file. A new image of one that was here before has no size for a frame or two, and the flame would flash whole. */
  private readonly sizes = new Map<string, Size>();

  /** `stood` is in the order it is drawn. A flame has the place of the thing that burns: the same one at the same foot. */
  show(stood: readonly Stood[]): void {
    this.moving = [];
    for (const flame of stood.filter((s) => s.layer === "flame")) {
      const own = stood.map((s) => s.layer !== "flame" && s.id === flame.id && s.x === flame.x && s.y === flame.y).lastIndexOf(true);
      const before = own < 0 ? [] : stood.slice(own + 1).filter(covers);
      if (before.length === 0) continue;
      const cut = (): void => { flame.frames.forEach((img) => { this.mask(img, flame, before); }); };
      cut();
      for (const img of [flame, ...before].flatMap((s) => s.frames)) if (!img.complete) img.addEventListener("load", cut);
      if (before.some((s) => s.frames.length > 1)) this.moving.push(cut);
    }
  }

  /** After a loop has turned: for the flames that one may stand before. */
  turned(): void {
    this.moving.forEach((cut) => { cut(); });
  }

  private size(img: HTMLImageElement): Size | undefined {
    if (img.naturalWidth > 0) this.sizes.set(img.src, { w: img.naturalWidth, h: img.naturalHeight });
    return this.sizes.get(img.src);
  }

  /** Shows `img` only where none of `before` is. One whose size isn't known yet cuts nothing, and its load asks again. */
  private mask(img: HTMLImageElement, at: Stood, before: readonly Stood[]): void {
    const own = this.size(img);
    if (!own) return;
    const cuts = before.flatMap((s) => s.frames.flatMap((over) => {
      const size = this.size(over);
      if (!size || over.style.visibility === "hidden") return [];
      const x = s.x - size.w / 2 - (at.x - own.w / 2), y = s.y - size.h - (at.y - own.h);
      return x < own.w && y < own.h && x + size.w > 0 && y + size.h > 0 ? [`url(${JSON.stringify(over.src)}) ${x}px ${y}px no-repeat`] : [];
    }));
    img.style.mask = cuts.length ? ["linear-gradient(#000, #000) subtract", ...cuts].join(", ") : "";
  }
}
