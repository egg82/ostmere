// The end of the close, and of the last open part of the story: a screen of its own, all its lines at once, and the button that goes on.
import { el, setText } from "../../ui/dom";
import { MoreCue } from "../../ui/morecue";
import type { Screen, ScreenContext } from "../shell/screen";
import { lightWord, Pictured } from "./picture";

export function endScreen(ctx: ScreenContext, past: Set<string>): Screen {
  const node = el("main", "end-screen");
  const picture = new Pictured(ctx.art);
  const words = el("div", "end-words");
  const on = el("button", "main-button");
  on.type = "button";
  let edge: string | null = null;
  on.addEventListener("click", () => {
    const key = `end:${edge}`;
    past.add(key);
    if (edge) ctx.actions.goingPast({ end_ids: [edge] }, () => past.delete(key));
    ctx.done();
  });
  on.addEventListener("keydown", (e) => { if (e.repeat && (e.key === "Enter" || e.key === " ")) e.preventDefault(); });   // a key held down since the scene before
  words.id = "end-words";
  on.setAttribute("aria-describedby", words.id);
  const cue = new MoreCue(words, words);
  node.append(picture.node, words, on);
  let drawn = "";
  return {
    node,
    draw: (view) => {
      const { end } = view;
      if (!end) return;
      picture.draw(view.picture, view.picture && ctx.word(lightWord(view.picture.light)));
      setText(on, end.button);
      edge = end.edge;
      const now = end.lines.map((l) => l.line).join(" ");
      if (now === drawn) return;
      drawn = now;
      words.replaceChildren(...end.title ? [el("h1", "", end.title)] : [], ...end.lines.map((l) => el("p", "", l.text)));
      cue.update();
      on.focus({ preventScroll: true });   // a screen reader reads the words with it
    },
  };
}
