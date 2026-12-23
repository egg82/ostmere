// The end of the close: a screen of its own, all its lines at once, and the button that goes on.
import { el, setText } from "../../ui/dom";
import type { Screen, ScreenContext } from "../shell/screen";
import { lightWord, Pictured } from "./picture";

export function endScreen(ctx: ScreenContext, past: Set<string>): Screen {
  const node = el("main", "end-screen");
  const picture = new Pictured(ctx.art);
  const words = el("div", "end-words");
  const on = el("button", "main-button");
  on.type = "button";
  on.addEventListener("click", () => { past.add("end"); ctx.done(); });
  words.tabIndex = -1;
  node.append(picture.node, words, on);
  let drawn = "";
  return {
    node,
    draw: (view) => {
      const { end } = view;
      if (!end) return;
      picture.draw(view.picture, view.picture && ctx.word(lightWord(view.picture.light)));
      setText(on, end.button);
      const now = end.lines.map((l) => l.line).join(" ");
      if (now === drawn) return;
      drawn = now;
      words.replaceChildren(...end.lines.map((l) => el("p", "", l.text)));
      words.focus({ preventScroll: true });   // a screen reader reads the words, and the button is next
    },
  };
}
