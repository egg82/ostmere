// The words didn't come: say so, and ask again when told to.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";

export function lost(ctx: ScreenContext, again: () => void): { readonly node: HTMLElement; show(on: boolean): void } {
  const node = el("div", "book-lost");
  const said = el("p"), retry = el("button", "quiet-button");
  retry.type = "button";
  retry.addEventListener("click", () => { tapFeedback(); again(); });
  node.append(said, retry);
  return {
    node,
    show: (on) => {
      node.hidden = !on;
      if (!on) return;
      setText(said, ctx.word("no_answer"));
      setText(retry, ctx.word("try_again"));
    },
  };
}
