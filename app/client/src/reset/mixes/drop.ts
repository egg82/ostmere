// What a button of the phone's strip or of the wide head opens over the page, under a shade. The same button, the shade or a
// choice shuts it, and so does a press on anything else, so one is open at a time (shell/pick/popup.ts).
import { el, tapFeedback } from "../../ui/dom";
import { popup, type Popup } from "../shell/pick/popup";

export interface Drop { node: HTMLElement; panel: HTMLElement; popup: Popup }

/** `node` takes no room of its own: `handle` stands where it is put. */
export function drop(handle: HTMLButtonElement, className: string, place: (panel: HTMLElement) => void): Drop {
  const node = el("span", "th-slot"), shade = el("span", "tq-shade"), panel = el("section", `tq ${className}`);
  shade.setAttribute("aria-hidden", "true");
  node.append(handle, shade, panel);
  const over = popup(node, handle, panel, () => { place(panel); });
  handle.addEventListener("click", () => {
    tapFeedback();
    if (over.open) over.shut();
    else over.show();
  });
  shade.addEventListener("click", () => { over.shut(); handle.focus(); });
  return { node, panel, popup: over };
}
