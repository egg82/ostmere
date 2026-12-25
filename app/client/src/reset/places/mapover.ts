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

/** The outline of all the parts together: wide strokes, with slightly narrower ones taken back out of them. A mask, so that
    what is drawn inside the Rim still shows. */
function rim(sheet: Sheet): SVGElement[] {
  if (!sheet.rim.length) return [];
  const id = `rim-${sheet.sheet}`, { width, height } = sheet.picture;
  const mask = svg("mask", { id, maskUnits: "userSpaceOnUse", x: 0, y: 0, width, height });
  for (const [stroke, wide] of [["#fff", 2 * (CLEAR + LINE)], ["#000", 2 * CLEAR]] as const)
    for (const { points } of sheet.rim) {
      const line = points.map((p, i) => `${i ? "L" : "M"}${p.x} ${p.y}`).join(" ");
      mask.append(svg("path", { class: "rim-part", d: points.length > 1 ? line : `${line} h0`, stroke, "stroke-width": wide }));
    }
  return [mask, svg("rect", { class: "rim-line", width, height, mask: `url(#${id})` })];
}

export function mapOver(node: SVGElement, sheet: Sheet): void {
  node.setAttribute("viewBox", `0 0 ${sheet.picture.width} ${sheet.picture.height}`);
  node.replaceChildren(...rim(sheet), ...sheet.lamps.map((l) => svg("circle", { class: `map-lamp ${l.lamp}`, cx: l.x, cy: l.y, r: LAMP })));
}

export function overlay(): SVGElement {
  return svg("svg", { class: "map-over", "aria-hidden": "true" });
}
