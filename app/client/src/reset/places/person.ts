// Somebody on the page of the place they are at, with any answer about them that can still be changed (SC20, SC32).
import { el, only } from "../../ui/dom";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";

type Person = View["people"][number];
export interface PersonRow { node: HTMLElement; draw(view: View, p: Person): void }

export function personRow(ctx: ScreenContext): PersonRow {
  const row = el("li", "place-person");
  let head: HTMLElement[] = [], made = "";
  let rows = new Map<string, Decided>();
  return {
    node: row,
    draw: (view, p) => {
      const says = JSON.stringify([p.person, p.face, p.name, p.doing, p.kept]);
      if (says !== made) {
        made = says;
        const said = el("div", "person-said");
        said.append(el("span", "person-name", p.doing ?? p.name));
        if (p.kept !== null) said.append(el("span", "person-kept", p.kept));
        head = [face(ctx.art, p.person, p.face, p.name), said];
      }
      rows = decidedRows(ctx, changeableOn(view, { person: p.person }), rows);
      only(row, [...head, ...Array.from(rows.values(), (r) => r.node)]);
    },
  };
}
