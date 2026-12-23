// Somebody on the page of the place they are at, with any answer about them that can still be changed (SC20, SC32).
import { el } from "../../ui/dom";
import { changeableCard, changeableOn } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";

export function personRow(ctx: ScreenContext, view: View, p: View["people"][number]): HTMLElement {
  const row = el("li", "place-person");
  const said = el("div", "person-said");
  said.append(el("span", "person-name", p.name), " ", el("span", "person-doing", p.doing));
  if (p.kept !== null) said.append(el("span", "person-kept", p.kept));
  row.append(face(ctx.art, p.person, p.face, p.name), said, ...changeableOn(view, { person: p.person }).map((c) => changeableCard(ctx, c)));
  return row;
}
