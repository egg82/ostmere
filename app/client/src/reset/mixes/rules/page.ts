// The day page (SC75, SC84): one day's list, the player's own until another is picked. Town opens it too, before the Rules tab is there,
// and for somebody who has no day that the player sets.
import { el, setText } from "../../../ui/dom";
import type { Tab, TabContext } from "../../shell/home";
import type { View } from "../../shell/screen";
import { listedDays } from "../shares";
import { dayFaces, personPick } from "../head";
import { dayFoot } from "./foot";
import { partOpen } from "../../shell/parts";
import { counter } from "../../work/count";
import { nowPart } from "./now";
import { ruleList } from "./rules";
import { dayWho } from "./who";

export function rulesTab(ctx: TabContext): Tab {
  const node = el("div", "rules-page");
  const title = el("h1", "heard-only");
  let owner = "";
  let shown: View | null = null;
  const show = (id: string): void => { owner = id; if (shown) draw(shown); };
  const who = personPick(ctx, show);
  const list = ruleList(ctx, ctx.toDay, ctx.drafts), faces = dayFaces(ctx), now = nowPart(ctx, ctx.drafts);
  const redraw = (): void => { if (shown) draw(shown); };
  const foot = dayFoot(ctx, redraw), about = dayWho(ctx, redraw);
  const count = counter(ctx, () => { if (node.isConnected) redraw(); });
  node.append(title, who.node, faces.node, about.node, now.node, list.node, list.make, about.answers, foot.node);

  function draw(view: View): void {
    shown = view;
    const found = view.days.find((d) => d.owner === owner);
    const person = view.people.find((p) => p.person === (found ? found.person ?? found.owner : owner));
    const theirs = found && (found === view.days[0] || partOpen(view, "mix")) ? found : undefined;
    const day = theirs ?? (person ? undefined : view.days[0]);
    setText(title, ctx.word("rules"));
    who.node.hidden = listedDays(view).length < 2;
    list.node.hidden = list.make.hidden = !day;
    faces.draw(view, day && day.person === null && day.kind !== "person" ? day : undefined);
    about.draw(view, person, day);
    now.draw(view, day, person);
    count(view);
    foot.draw(view, day, person);
    const listed = [...new Set([...listedDays(view), ...(day ? [day] : [])])].map((d) => ({ id: d.owner, text: d.name }));
    who.draw(day ? listed : [...listed, { id: owner, text: person!.name }], day?.owner ?? owner);
    if (day) list.draw(view, day);
    else list.left();
  }

  return { node, draw, showDay: show, showRule: list.show, tapped: () => { show(""); }, left: () => { owner = ""; list.left(); now.left(); foot.left(); } };
}
