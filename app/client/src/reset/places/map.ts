// The drawn map (SC34): one sheet at a time of those that have opened, as the payload has it. Each place on it is a small mark
// with its name beside it to tap, where there is room for one; the list under the map has them all.
import { crosses, type Box } from "../../game/book/maplayout";
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import { Pictured } from "../scene/picture";
import type { ScreenContext, View } from "../shell/screen";
import { pageOf } from "../talk/leads";
import { LAMP, mapOver, overlay } from "./mapover";
import { opens } from "../sound/press";

type Sheet = View["map"][number];
type Mark = Sheet["marks"][number];

/** How far from its mark a name is tried, in pixels, nearest first. */
const GAPS = [2, 16, 36];
const DOT = 14;
/** How far a hide's own edge comes in from the drawing's, in the sheet's pixels (tools/scene/charts/hide.py). */
const EDGE = 38;

/** Where a name of this size may stand by its dot: right, left, below, above, then corner to corner, each pushed back onto the sheet. */
function beside(dot: Box, w: number, h: number, sheet: { w: number; h: number }): Box[] {
  const cx = dot.x + dot.w / 2, cy = dot.y + dot.h / 2;
  return GAPS.flatMap((g) => {
    const right = dot.x + dot.w + g, left = dot.x - g - w, below = dot.y + dot.h + g, above = dot.y - g - h, x = cx - w / 2, y = cy - h / 2;
    return ([[right, y], [left, y], [x, below], [x, above], [right, below], [left, below], [right, above], [left, above]] as const)
      .map(([bx, by]) => ({ x: Math.max(0, Math.min(sheet.w - w, bx)), y: Math.max(0, Math.min(sheet.h - h, by)), w, h }));
  });
}

/** Where the middle of something this long goes, so that all of it is on the sheet and clear of its edge. */
export function within(middle: number, long: number, room: number, edge: number): number {
  const half = long / 2 + edge;
  return half * 2 > room ? room / 2 : Math.max(half, Math.min(room - half, middle));
}

/** A name that leads nowhere: writing on the sheet, and no button. */
function written(name: Sheet["names"][number], sheet: { width: number; height: number }): HTMLElement {
  const node = el("span", "map-word", name.text);
  node.style.left = `${(100 * name.x) / sheet.width}%`;
  node.style.top = `${(100 * name.y) / sheet.height}%`;
  return node;
}

export class DrawnMap {
  readonly node = el("section", "drawn-map");
  private readonly bar = el("nav", "sheet-bar");
  private readonly title = el("h2", "group-title");
  private readonly frame = el("div", "map-frame");
  private readonly over = el("div", "map-marks");
  private readonly written = el("div", "map-words");
  private readonly picture: Pictured;
  private readonly lines = overlay();
  private tabs = new Map<string, { node: HTMLButtonElement }>();
  private names = new Map<string, { node: HTMLButtonElement }>();
  private on: string | null = null;
  private marks: Mark[] = [];
  private words: Sheet["names"] = [];
  private lamps: Sheet["lamps"] = [];
  private size = { width: 1, height: 1 };
  private view: View | null = null;

  /** `turned`: another sheet was picked. */
  constructor(private readonly ctx: ScreenContext, private readonly turned: () => void) {
    this.picture = new Pictured(ctx.art);
    this.frame.append(this.picture.node, this.lines, this.written, this.over);
    this.node.append(this.bar, this.title, this.frame);
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => this.place()).observe(this.frame);
  }

  /** How many sheets are still to be looked at. */
  fresh(view: View): number {
    return view.map.filter((s) => this.ctx.fresh.marked(s.sheet, s.new)).length;
  }

  draw(view: View): void {
    this.view = view;
    const sheet = view.map.find((s) => s.sheet === this.on) ?? view.map.find((s) => this.ctx.fresh.marked(s.sheet, s.new)) ?? view.map[0];
    this.node.hidden = !sheet;
    if (!sheet) return;
    this.on = sheet.sheet;
    this.drawSheet(view, sheet);
    this.ctx.fresh.open(sheet.sheet, sheet.new);
    this.drawBar(view, sheet);   // after: the sheet in front of the player isn't counted as unseen
  }

  private said(node: HTMLElement, words: string, isNew: boolean): void {
    setText(node, words);
    if (isNew) node.append(" ", el("span", "news", this.ctx.word("new_entry")));
  }

  private drawBar(view: View, up: Sheet): void {
    const many = view.map.length > 1;
    this.tabs = keyed(this.bar, many ? view.map : [], (s) => s.sheet, this.tabs, (s) => {
      const button = el("button", "sheet-tab");
      button.type = "button";
      button.dataset["sheet"] = s.sheet;
      opens(button);
      button.addEventListener("click", () => { tapFeedback(); this.on = s.sheet; this.turned(); });
      return { node: button };
    });
    for (const s of many ? view.map : []) {
      const button = this.tabs.get(s.sheet)!.node;
      this.said(button, s.title, this.ctx.fresh.marked(s.sheet, s.new));
      if (s === up) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
    }
    this.bar.hidden = !many;
  }

  private drawSheet(view: View, sheet: Sheet): void {
    const { picture } = sheet;
    this.size = picture;
    this.said(this.title, sheet.title, this.ctx.fresh.marked(sheet.sheet, sheet.new));
    this.picture.node.style.aspectRatio = `${picture.width} / ${picture.height}`;
    this.picture.draw(picture, null);   // a sheet on a wall has no time of day
    mapOver(this.lines, sheet);
    this.lamps = sheet.lamps;
    this.words = sheet.names;
    this.written.replaceChildren(...sheet.names.map((n) => written(n, picture)));
    // the order they are read in: from the top, then from the left
    this.marks = sheet.marks.filter((m) => pageOf(view, { to: "place", id: m.place, words: m.name }) ?? view.roads.some((r) => r.road === m.place))
      .sort((a, b) => a.y - b.y || a.x - b.x);
    this.names = keyed(this.over, this.marks, (m) => m.place, this.names, (m) => this.mark(m.place));
    for (const m of this.marks) {
      const button = this.names.get(m.place)!.node;
      const place = view.places.find((p) => p.place === m.place);
      this.said(button, m.name, !!place && this.ctx.fresh.marked(m.place, place.new));
      button.style.setProperty("--x", `${(100 * m.x) / picture.width}%`);
      button.style.setProperty("--y", `${(100 * m.y) / picture.height}%`);
    }
    this.place();
  }

  private mark(id: string): { node: HTMLButtonElement } {
    const button = el("button", "map-name");
    button.type = "button";
    button.dataset["place"] = id;
    opens(button);
    button.addEventListener("click", () => {
      tapFeedback();
      const at = this.view?.places.some((p) => p.place === id);
      this.ctx.goTo({ page: at ? "place" : "road", id });
    });
    // the mark on the sheet is the pin's too: the pair lights under a mouse (css/lit.css)
    const mark = (is: boolean): void => { this.frame.querySelector(`.map-dot[data-place="${id}"]`)?.classList.toggle("lit", is); };
    button.addEventListener("pointerenter", () => mark(true));
    button.addEventListener("pointerleave", () => mark(false));
    return { node: button };
  }

  /** Puts each mark's dot on the sheet and its name in clear space beside it. A name with none is left to the list. */
  private place(): void {
    const w = this.frame.clientWidth, h = this.frame.clientHeight;
    if (!(w > 0) || !(h > 0)) return;
    const dots = new Map<string, Box>(this.marks.map((m) => [m.place,
      { x: (w * m.x) / this.size.width - DOT / 2, y: (h * m.y) / this.size.height - DOT / 2, w: DOT, h: DOT }]));
    for (const m of this.marks) {   // measured in the corner: by the far edge a name is squeezed as it is measured
      const node = this.names.get(m.place)!.node;
      node.hidden = false;
      node.style.left = node.style.top = "0";
    }
    const words = Array.from(this.written.children) as HTMLElement[];   // placed by their middles (css/map.css)
    this.words.forEach((name, i) => {
      const node = words[i]!, edge = (w * EDGE) / this.size.width;
      node.style.left = `${within((w * name.x) / this.size.width, node.offsetWidth, w, edge)}px`;
      node.style.top = `${within((h * name.y) / this.size.height, node.offsetHeight, h, edge)}px`;
    });
    const lamps = this.lamps.map((l) => ({ x: (w * (l.x - LAMP)) / this.size.width, y: (h * (l.y - LAMP)) / this.size.height, w: (w * 2 * LAMP) / this.size.width, h: (h * 2 * LAMP) / this.size.height }));
    const taken: Box[] = [...dots.values(), ...lamps, ...words.map((n) => ({ x: n.offsetLeft - n.offsetWidth / 2, y: n.offsetTop - n.offsetHeight / 2, w: n.offsetWidth, h: n.offsetHeight }))];
    for (const m of this.marks) {
      const node = this.names.get(m.place)!.node;
      const spot = beside(dots.get(m.place)!, node.offsetWidth, node.offsetHeight, { w, h }).find((s) => !taken.some((t) => crosses(s, t)));
      node.hidden = !spot;
      if (!spot) continue;
      taken.push(spot);
      node.style.left = `${spot.x}px`;
      node.style.top = `${spot.y}px`;
    }
    this.dots(dots);
  }

  private dots(at: ReadonlyMap<string, Box>): void {
    for (const old of Array.from(this.frame.querySelectorAll(".map-dot"))) old.remove();
    for (const [place, box] of at) {
      const dot = el("i", "map-dot");
      dot.dataset["place"] = place;
      dot.setAttribute("aria-hidden", "true");
      dot.style.left = `${box.x}px`;
      dot.style.top = `${box.y}px`;
      this.frame.append(dot);
    }
  }
}
