// What is drawn over a sheet of the map from its figures, not from drawings: the Rim's outline and the cairns' lamps (SC34).
import type { Wire } from "../../api/reset";

type Sheet = Wire["View"]["map"][number];

const SVG = "http://www.w3.org/2000/svg";
/** The Rim clears this far to each side of its lines, in the sheet's pixels, and its own line is this thick. */
const CLEAR = 45, LINE = 4;
/** A lamp's radius, in the sheet's pixels. */
export const LAMP = 8;

function svg(tag: string, set: Record<string, string | number>): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(set))
    if (name === "class") node.classList.add(...String(value).split(" "));
    else node.setAttribute(name, String(value));
  return node;
}

/** A band round the outline of all the parts together, from `near` to `far` pixels out of their lines: wide strokes, with
    narrower ones taken back out of them. A mask, so that what is drawn inside it still shows. */
function band(sheet: Sheet, name: string, near: number, far: number, set: Record<string, string>): SVGElement[] {
  const id = `${name}-${sheet.sheet}`, { width, height } = sheet.picture;
  const mask = svg("mask", { id, maskUnits: "userSpaceOnUse", x: 0, y: 0, width, height });
  for (const [stroke, wide] of [["#fff", 2 * far], ["#000", 2 * near]] as const)
    for (const { points } of sheet.rim) {
      const line = points.map((p, i) => `${i ? "L" : "M"}${p.x} ${p.y}`).join(" ");
      mask.append(svg("path", { class: "rim-part", d: points.length > 1 ? line : `${line} h0`, stroke, "stroke-width": wide }));
    }
  return [mask, svg("rect", { ...set, width, height, mask: `url(#${id})` })];
}

/** What the dunes are cut from: small lumps of uneven size, run into each other here and thin there, so that their band is no
    second line. */
function sand(id: string): SVGElement {
  const tile = svg("pattern", { id, patternUnits: "userSpaceOnUse", width: 46, height: 42 });
  for (const [cx, cy, rx, ry] of [[9, 8, 9, 6], [27, 6, 8, 5], [39, 16, 7, 7], [17, 20, 10, 7], [32, 29, 10, 6], [8, 32, 8, 6], [23, 36, 7, 5]] as const)
    tile.append(svg("ellipse", { class: "rim-dune", cx, cy, rx, ry }));
  return tile;
}

function rim(sheet: Sheet): SVGElement[] {
  if (!sheet.rim.length) return [];
  const line = band(sheet, "rim", CLEAR, CLEAR + LINE, { class: "rim-line" });
  if (!sheet.dunes) return line;
  const id = `sand-${sheet.sheet}`;
  return [...line, sand(id), ...band(sheet, "dunes", CLEAR + LINE + 6, CLEAR + LINE + 18, { class: "rim-dunes", fill: `url(#${id})` })];
}

export function mapOver(node: SVGElement, sheet: Sheet): void {
  node.setAttribute("viewBox", `0 0 ${sheet.picture.width} ${sheet.picture.height}`);
  node.replaceChildren(...rim(sheet), ...sheet.lamps.map((l) => svg("circle", { class: `map-lamp ${l.lamp}`, cx: l.x, cy: l.y, r: LAMP })));
}

export function overlay(): SVGElement {
  return svg("svg", { class: "map-over", "aria-hidden": "true" });
}
