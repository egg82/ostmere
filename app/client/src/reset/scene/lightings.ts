// When each picture's light began to come, as this page heard of it. A view says only what the light is, so the first one a
// page hears of a picture, as after a reload, is there at once.
import type { Wire } from "../../api/reset";

type Picture = Wire["Picture"];
/** What a light comes on from, and the seconds since it began. */
export interface Coming { readonly from: Picture["light"]; readonly s: number }

export class Lightings {
  private readonly heard = new Map<string, { light: Picture["light"]; from: Picture["light"] | null; at: number }>();

  constructor(private readonly clock: () => number) {}

  hear(pictures: readonly (Picture | null)[]): void {
    for (const picture of pictures) {
      if (!picture) continue;
      const was = this.heard.get(picture.drawing);
      if (was?.light !== picture.light) this.heard.set(picture.drawing, { light: picture.light, from: was?.light ?? null, at: this.clock() });
    }
  }

  coming(picture: Picture): Coming | null {
    const heard = this.heard.get(picture.drawing);
    return heard?.from ? { from: heard.from, s: (this.clock() - heard.at) / 1000 } : null;
  }
}
