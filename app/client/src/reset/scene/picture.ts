// A Picture of the wire's, drawn: what it stands on, then its pieces and people by where their feet are, in its light. It fills
// its box and keeps what matters in view. A thing to tap has a ring and a pointer over it.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { Art } from "../shell/art";
import { Ash } from "./ash";
import { cover, heldIn, least, type Placed } from "./cover";
import type { Coming } from "./lightings";
import { ordered } from "./layers";
import { Lights } from "./lights";
import { filesOf, Loops } from "./loop";
import { Masks } from "./masks";
import { opens } from "../sound/press";

type Picture = Wire["Picture"];
/** `toned`: drawn with less colour than the rest, as today's game draws them. The wire has no such field yet. */
type Figure = Picture["figures"][number] & { toned?: boolean };
type Spot = { x: number; y: number };

/** Today's filter for each light (tools/scene/frame/grades.py; its `warm` is day and morning here). The colour over it is
    picture.css's. */
const WARM = "brightness(1.04) saturate(1.1) contrast(1.2)";
const FILTERS: Record<Picture["light"], string> = {
  dark: "brightness(0.5) saturate(0.6) contrast(1.1)",
  cold: "brightness(0.95) saturate(1.0) contrast(1.18)",
  morning: WARM,
  day: WARM,
  dusk: "brightness(0.66) saturate(0.7) contrast(1.22)",
  night: "brightness(0.64) saturate(0.65) contrast(1.12)",
};

export const filterFor = (light: Picture["light"]): string => FILTERS[light];

/** The light's own word. The words have none for the opening's dark, which is read out as the night, nor for its cold,
    which is the day. */
export const lightWord = (light: Picture["light"]): Exclude<Picture["light"], "dark" | "cold"> =>
  light === "dark" ? "night" : light === "cold" ? "day" : light;

export class Pictured {
  readonly node = el("div", "picture");
  private readonly drawn = el("div", "picture-drawn");
  private readonly mark = el("button", "tap-mark");
  private readonly ash = new Ash();
  private readonly wash = el("div", "wash");
  private readonly lit = el("div", "picture-drawn picture-lit");
  private readonly burning = el("div", "picture-drawn picture-burning");
  private readonly loops = new Loops();
  private readonly lights = new Lights();
  private readonly masks = new Masks();
  /** Where each who has no drawing stands by the sheets: the marker may be held in from there. */
  private readonly feet = new WeakMap<HTMLElement, Spot>();
  private picture: Picture | null = null;
  private spot: Spot | null = null;
  private onTap: () => void = () => undefined;

  constructor(private readonly art: Art) {
    this.drawn.setAttribute("role", "img");
    this.mark.type = "button";
    opens(this.mark);
    this.mark.hidden = true;
    this.mark.tabIndex = -1;   // the button with the thing's name does the same, and is the one that is read out
    this.mark.setAttribute("aria-hidden", "true");
    this.mark.addEventListener("click", () => this.onTap());
    for (const part of [this.ash.node, this.burning, this.lit]) part.setAttribute("aria-hidden", "true");
    this.node.append(this.drawn, this.ash.node, this.wash, this.burning, this.lit, this.mark);
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => this.fit()).observe(this.node);
  }

  /** `light` is the light's own word, for a screen reader. Null: there is none to say. No picture: nothing is shown.
      `coming`: the light goes on from where it has got to (picture.css, its seconds). */
  draw(picture: Picture | null, light: string | null, coming: Coming | null = null): void {
    this.node.classList.toggle("eases", picture !== null && this.picture?.drawing === picture.drawing);
    this.picture = picture;
    this.node.hidden = picture === null;
    if (!picture) return;
    this.drawn.setAttribute("aria-label", light === null ? picture.shows : `${picture.shows}, ${light}`);
    for (const part of [this.drawn, this.ash.node, this.burning, this.lit]) Object.assign(part.style, { width: `${picture.width}px`, height: `${picture.height}px` });
    this.ash.show(picture.ash, picture.ash_amount, this.art.drawing("ash"));
    if (coming) {
      // taken in as it was, with nothing easing, so that the light has something to come on from
      this.node.classList.remove("eases");
      this.light(coming.from);
      void this.node.offsetWidth;
      this.node.classList.add("eases");
    }
    for (const part of [this.drawn, this.ash.node, this.wash]) part.style.transitionDelay = coming ? `${-coming.s}s` : "";
    this.light(picture.light);
    const still = this.loops.still();
    const stood = ordered([
      ...picture.pieces.map((p) => ({ id: p.piece, x: p.x, y: p.y, layer: p.layer, srcs: filesOf(p, still).map((file) => this.art.piece(p.piece, file)), loop: p.loop, who: null })),
      ...picture.figures.map((f: Figure) => ({ id: f.sprite, x: f.x, y: f.y, layer: undefined, srcs: [this.art.figure(f.sprite, f.pose)], loop: null, who: f })),
    ]).map((s) => {
      const { who } = s;
      return { ...s, frames: s.srcs.map((src) => {
        const img = image(who?.toned ? "stood toned" : s.layer === "ground_light" ? "stood glow" : s.layer === "laid" ? "stood laid" : "stood", src, who ? () => this.marker(who, s) : undefined);
        put(img, s);
        if (who) img.addEventListener("error", () => { this.fit(); });   // after image()'s own: the marker is in by then
        return img;
      }) };
    });
    this.drawn.replaceChildren(image("ground", this.art.drawing(picture.drawing)), ...stood.filter((s) => s.layer !== "flame" && s.layer !== "light").flatMap((s) => s.frames));
    this.burning.replaceChildren(...stood.filter((s) => s.layer === "flame").flatMap((s) => s.frames));
    const lights = stood.filter((s) => s.layer === "light").flatMap((s) => s.frames);
    this.lit.replaceChildren(...lights);
    this.lights.show(lights);
    this.masks.show(stood);
    this.loops.show(stood.flatMap(({ loop, frames }) => loop && frames.length > 1 ? [{ loop, frames }] : []), () => { this.masks.turned(); });
    this.fit();
  }

  private marker(who: Figure, at: Spot): HTMLElement {
    const node = initial(who, at);
    this.feet.set(node, at);
    return node;
  }

  /** Every marker stands whole in what shows of the picture, however near an edge its place is. */
  private hold(at: Placed): void {
    const nodes = (Array.from(this.drawn.querySelectorAll(".unseen")) as HTMLElement[]).filter((n) => n.offsetWidth > 0);
    if (!nodes.length || !(this.node.clientWidth > 0)) return;
    const shows = { l: -at.left / at.scale, t: -at.top / at.scale, r: (this.node.clientWidth - at.left) / at.scale, b: (this.node.clientHeight - at.top) / at.scale };
    const feet = nodes.map((n) => this.feet.get(n)!);
    heldIn(feet, { w: nodes[0]!.offsetWidth, h: nodes[0]!.offsetHeight }, shows).forEach((spot, i) => { put(nodes[i]!, spot); });
  }

  private light(light: Picture["light"]): void {
    this.node.dataset.light = light;
    this.drawn.style.filter = this.ash.node.style.filter = filterFor(light);
  }

  /** Marks the thing a line waits for, or nothing. */
  point(spot: Spot | null, onTap: () => void = () => undefined): void {
    this.spot = spot;
    this.onTap = onTap;
    this.mark.hidden = spot === null;
    this.fit();
  }

  get marked(): HTMLElement {
    return this.mark;
  }

  private fit(): void {
    const { picture, spot } = this;
    if (!picture) return;
    this.node.style.maxHeight = this.node.clientWidth > 0 ? `${picture.height * least(this.node.clientWidth, [picture.width, picture.height])}px` : "";   // no taller than its whole width allows: nothing at the sides is cut
    const middle = spot ?? picture.focus ?? { x: picture.width / 2, y: picture.height / 2 };
    const at = cover([this.node.clientWidth, this.node.clientHeight], [picture.width, picture.height], [middle.x, middle.y]);
    this.drawn.style.transform = this.ash.node.style.transform = this.burning.style.transform = this.lit.style.transform = `translate(${at.left}px, ${at.top}px) scale(${at.scale})`;
    this.hold(at);
    if (!spot) return;
    const half = this.mark.offsetWidth / 2;   // the ring stays whole when its thing is at the edge
    const within = (value: number, room: number): number => Math.max(half, Math.min(room - half, value));
    this.mark.style.left = `${within(at.left + spot.x * at.scale, this.node.clientWidth)}px`;
    this.mark.style.top = `${within(at.top + spot.y * at.scale, this.node.clientHeight)}px`;
  }
}

/** Somebody with no drawing still stands there, as the first letter of their name. */
function initial(who: Figure, at: Spot): HTMLElement {
  const node = el("span", "stood unseen", who.name.charAt(0).toUpperCase());
  put(node, at);
  return node;
}

function put(node: HTMLElement, at: Spot): void {
  node.style.left = `${at.x}px`;
  node.style.top = `${at.y}px`;
}

/** A drawing that is missing is left out, or `instead` of it stands there. */
function image(className: string, src: string, instead?: () => HTMLElement): HTMLImageElement {
  const img = el("img", className);
  img.alt = "";
  img.addEventListener("error", () => { if (instead) img.replaceWith(instead()); else img.remove(); });
  img.crossOrigin = "anonymous";   // as a CSS mask asks for it (masks.ts), or the browser asks the server twice
  img.src = src;
  return img;
}
