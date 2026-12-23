// The town, where the player is when nothing plays. The screens to come take its place.
import { el, setText } from "../../ui/dom";
import { Pictured } from "../scene/picture";
import { Newest } from "../questions/newest";
import type { Screen, ScreenContext } from "./screen";

export function townScreen(ctx: ScreenContext): Screen {
  const node = el("main", "town-screen");
  const name = el("h1", "screen-title");
  const picture = new Pictured(ctx.art);
  const newest = new Newest(ctx);
  node.append(picture.node, name, newest.node);
  return {
    node,
    draw: (view) => {
      setText(name, view.town);
      picture.draw(view.picture, ctx.word(view.picture.light));
      newest.draw(view);
    },
  };
}
