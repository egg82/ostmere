// The ash in the air of a picture: one drawing, repeated from the picture's top left corner over each part that is out of doors.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";

type Box = Wire["Picture"]["ash"][number];

/** What falls is as much higher than its part as the drawing is, so that it falls by one drawing and begins again unseen (css/scene.css). */
const over = (boxes: readonly Box[], src: string): HTMLElement[] => boxes.map((box) => {
  const part = el("div", "ash"), falling = el("div", "ash-falling");
  Object.assign(part.style, { left: `${box.x0}px`, top: `${box.y0}px`, width: `${box.x1 - box.x0}px`, height: `${box.y1 - box.y0}px` });
  Object.assign(falling.style, { backgroundImage: `url("${src}")`, backgroundPosition: `${-box.x0}px ${-box.y0}px` });
  part.append(falling);
  return part;
});

export class Ash {
  readonly node = el("div", "picture-drawn picture-ash");
  private shown = "";

  /** The same again leaves it be, or it would jump back to where it began. */
  show(boxes: readonly Box[], src: string): void {
    const now = JSON.stringify([boxes, src]);
    if (now === this.shown) return;
    this.shown = now;
    this.node.replaceChildren(...over(boxes, src));
  }
}
