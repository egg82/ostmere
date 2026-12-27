// The Rules tab (SC75): one day's list, the player's own until another is picked.
import { el, setText } from "../../../ui/dom";
import type { Tab, TabContext } from "../../shell/home";
import type { View } from "../../shell/screen";
import { listedDays } from "../shares";
import { dayFaces, personPick } from "../head";
import { dayFoot } from "./foot";
import { nowPart } from "./now";
import { ruleList } from "./rules";

export function rulesTab(ctx: TabContext): Tab {
  const node = el("div", "rules-page");
  const title = el("h1", "heard-only");
  let owner = "";
  let shown: View | null = null;
  const show = (id: string): void => { owner = id; if (shown) draw(shown); };
  const who = personPick(ctx, show);
  const list = ruleList(ctx, ctx.toDay), faces = dayFaces(ctx), now = nowPart(ctx, ctx.drafts);
  const foot = dayFoot(ctx, () => { if (shown) draw(shown); });
  node.append(title, who.node, faces.node, now.node, list.node, foot.node);

  function draw(view: View): void {
    shown = view;
    const day = view.days.find((d) => d.owner === owner) ?? view.days[0];
    setText(title, ctx.word("rules"));
    who.node.hidden = listedDays(view).length < 2;
    list.node.hidden = !day;
    faces.draw(view, day && day.person === null && day.kind !== "person" ? day : undefined);
    now.draw(view, day);
    foot.draw(view, day);
    if (!day) return;
    who.draw(listedDays(view).map((d) => ({ id: d.owner, text: d.name })), day.owner);
    list.draw(view, day);
  }

  return { node, draw, showDay: show, showRule: list.show, left: () => { owner = ""; now.left(); foot.left(); } };
}
