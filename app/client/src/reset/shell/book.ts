// The Book's tab. Its "Waiting on you" list is the part of it that is built.
import { el, setText } from "../../ui/dom";
import { waitingList } from "../questions/waiting";
import type { Screen, ScreenContext } from "./screen";

export function bookScreen(ctx: ScreenContext): Screen {
  const node = el("div", "book-screen");
  const name = el("h1", "screen-title");
  const list = waitingList(ctx);
  node.append(name, list.node);
  return {
    node,
    draw: (view) => {
      setText(name, ctx.word("heading/waiting"));
      list.draw(view);
    },
  };
}
