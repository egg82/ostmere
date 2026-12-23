// The town's own tab: its picture. The screens to come take its place.
import { el, setText } from "../../ui/dom";
import { Pictured } from "../scene/picture";
import type { Tab } from "./home";
import type { ScreenContext } from "./screen";

export function townScreen(ctx: ScreenContext): Tab {
  const node = el("div", "town-screen");
  const name = el("h1", "screen-title");
  const picture = new Pictured(ctx.art);
  node.append(picture.node, name);
  return {
    node,
    draw: (view) => {
      setText(name, view.town);
      picture.draw(view.picture, ctx.word(view.picture.light));
    },
    showPlace: () => { picture.node.scrollIntoView({ block: "start" }); },   // a place has no page of its own yet
  };
}
