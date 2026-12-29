// The ash in the air of a picture: one drawing, repeated from the picture's top left corner over each part that is out of doors.
// More of it is the same drawing again over itself, each a little further along.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";

type Box = Wire["Picture"]["ash"][number];

/** How far each further one is set across and down: no simple part of the drawing's 480 x 288, or its specks would stand in rows. */
const ALONG = [173, 101] as const;

/** What falls is as much higher than its part as the drawing is, so that it falls by one drawing and begins again unseen (css/scene.css). */
const over = (boxes: readonly Box[], amount: number, src: string): HTMLElement[] => boxes.map((box) => {
  const part = el("div", "ash"), falling = el("div", "ash-falling");
  Object.assign(part.style, { left: `${box.x0}px`, top: `${box.y0}px`, width: `${box.x1 - box.x0}px`, height: `${box.y1 - box.y0}px` });
  const each = Array.from({ length: amount }, (_, i) => i);
  Object.assign(falling.style, {
    backgroundImage: each.map(() => `url("${src}")`).join(", "),
    backgroundPosition: each.map((i) => `${i * ALONG[0] - box.x0}px ${i * ALONG[1] - box.y0}px`).join(", "),
  });
  part.append(falling);
  return part;
});

export class Ash {
  readonly node = el("div", "picture-drawn picture-ash");
  private shown = "";

  /** The same again leaves it be, or it would jump back to where it began. */
  show(boxes: readonly Box[], amount: number, src: string): void {
    const now = JSON.stringify([boxes, amount, src]);
    if (now === this.shown) return;
    this.shown = now;
    this.node.replaceChildren(...over(boxes, amount, src));
  }
}
