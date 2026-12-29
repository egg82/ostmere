import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { closes } from "../sound/press";

/** The small Dismiss at the top right corner of what it takes away. */
export function cross(ctx: ScreenContext, off: () => void): HTMLButtonElement {
  const button = el("button", "cross", "\u2715");
  button.type = "button";
  closes(button);
  button.setAttribute("aria-label", ctx.word("dismiss"));
  button.addEventListener("click", off);
  return button;
}
