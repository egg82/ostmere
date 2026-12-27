// A person's face, over the first letter of their name in a hue of their own, which is what shows when there is no drawing.
import { el } from "../../ui/dom";
import type { Art } from "../shell/art";

const HUES = 6;   // css/tokens.css, .hue-0 to .hue-5

export function face(art: Art, person: string, id: string | null, name: string, idle = false): HTMLElement {
  const hue = Array.from(person).reduce((sum, c) => sum + c.charCodeAt(0), 0) % HUES;
  const node = el("span", `face hue-${hue}${idle ? " idle-mark" : ""}`, name.charAt(0).toUpperCase());
  node.setAttribute("aria-hidden", "true");
  if (id !== null) {
    const img = el("img");
    img.alt = "";
    img.addEventListener("error", () => img.remove());
    img.src = art.face(id);
    node.append(img);
  }
  return node;
}
