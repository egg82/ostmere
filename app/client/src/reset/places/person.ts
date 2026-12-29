// Somebody on the page of the place they are at, with any answer about them that can still be changed (SC20, SC32).
import { el, only } from "../../ui/dom";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { hurtNow } from "../party/hurt";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { idleDay, idleSaid } from "./idle";
import { shortJobs } from "./townsrow";

type Person = View["people"][number];
export interface PersonRow { node: HTMLElement; draw(view: View, p: Person): void }

export function personRow(ctx: ScreenContext): PersonRow {
  const row = el("li", "place-person");
  let head: HTMLElement[] = [], made = "";
  let rows = new Map<string, Decided>();
  return {
    node: row,
    draw: (view, p) => {
      const hurt = hurtNow(ctx, view, p.person), lies = p.stands_idle && hurt === null;
      const idle = lies ? idleSaid(ctx, view, idleDay(view, p)) : p.day_off && hurt === null ? ctx.word("off_short") : "";
      const short = shortJobs(ctx, view, p);
      const says = JSON.stringify([p.person, p.face, p.name, p.doing, p.kept, hurt, idle, short.map((n) => n.textContent)]);
      if (says !== made) {
        made = says;
        const said = el("div", "person-said");
        said.append(el("span", "person-name", (!idle && hurt === null && p.doing) || p.name));
        if (hurt !== null) said.append(el("span", "hurt-until", hurt));
        if (idle) said.append(el("span", "person-idle", idle));
        if (p.kept !== null) said.append(el("span", "person-kept", p.kept));
        said.append(...short);
        head = [face(ctx.art, p.person, p.face, p.name, lies), said];
      }
      rows = decidedRows(ctx, changeableOn(view, { person: p.person }), rows);
      only(row, [...head, ...Array.from(rows.values(), (r) => r.node)]);
    },
  };
}
