// The one steady ring, on the card that the engine says is the next to tap. A question that waits has the page's one outline, so it hides this.
import type { View } from "../shell/screen";
import type { Card } from "./facts";

export const ring = (node: HTMLElement, card: Card, view: View): void => {
  node.classList.toggle("glow", card.glows && view.questions.length === 0);
};
