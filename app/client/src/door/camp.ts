// The picture on the front page: the new game's camp once its first fire is lit, a row of the server's own that the page holds
// (app/tools/front_picture.py), drawn by the game's own Pictured and cropped around the fire at a whole-number scale.
import type { Wire } from "../api/reset";
import { moveEndless } from "../reset/motion/endless";
import { Pictured } from "../reset/scene/picture";
import { servedArt } from "../reset/shell/art";
import { place } from "../scene/crop";

const HOLD: [number, number] = [0.5, 0.58];   // the fire sits a little below the middle
const BESIDE = 20;   // art pixels: half of somebody, and a little air

/** Nothing is drawn where the page holds no row: a server run with no image built. */
export function camp(stage: HTMLElement): void {
  const picture = JSON.parse(document.getElementById("camp")?.textContent ?? "null") as Wire["Picture"] | null;
  if (!picture) return;
  const { width, height, focus, figures } = picture;
  const drawn = new Pictured(servedArt);
  drawn.node.classList.add("front-camp");
  const fit = (): void => {
    const at = place([stage.clientWidth, stage.clientHeight], window.devicePixelRatio, [width, height], { hold: HOLD, focus: focus ? [focus.x, focus.y] : [width / 2, height / 2] });
    const pixel = at.width / width;
    // on a phone the fire gives way as far as it must for whoever is beside it to be whole
    const left = figures.reduce((x, who) => Math.min(Math.max(x, (BESIDE - who.x) * pixel), stage.clientWidth - (who.x + BESIDE) * pixel), at.left);
    Object.assign(drawn.node.style, { left: `${left}px`, top: `${at.top}px`, width: `${at.width}px`, height: `${at.height}px` });
  };
  fit();
  stage.prepend(drawn.node);
  new ResizeObserver(fit).observe(stage);
  moveEndless(document);
  drawn.draw(picture, null);
}
