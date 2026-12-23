// From the map to the Rim screen (SC36) and to each road's page (SC35), for those that have opened.
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View, Where } from "../shell/screen";

export class Ways {
  readonly node = el("nav", "map-ways");
  private readonly rim = el("button", "quiet-button to-rim");
  private readonly head = el("h2", "group-title");
  private readonly roads = el("div", "road-list");
  private rows = new Map<string, { node: HTMLButtonElement }>();

  constructor(private readonly ctx: ScreenContext) {
    this.rim.type = "button";
    this.to(this.rim, { page: "rim", id: "rim" });
    this.node.append(this.rim, this.head, this.roads);
  }

  private to(button: HTMLElement, where: Where): void {
    button.addEventListener("click", () => { tapFeedback(); this.ctx.goTo(where); });
  }

  draw(view: View): void {
    const { ctx } = this;
    this.rim.hidden = view.needs.length === 0;
    if (!this.rim.hidden) {
      setText(this.rim, ctx.word("heading/rim"));
      const opened = view.screens.find((s) => s.screen === "needs");
      if (opened && ctx.fresh.marked("needs", opened.new)) this.rim.append(" ", el("span", "news", ctx.word("new_entry")));
    }
    this.head.hidden = view.roads.length === 0;
    if (!this.head.hidden) setText(this.head, ctx.word("heading/next_raid"));
    this.rows = keyed(this.roads, view.roads, (r) => r.road, this.rows, (r) => {
      const button = el("button", "place-row road-row");
      button.type = "button";
      button.dataset["road"] = r.road;
      this.to(button, { page: "road", id: r.road });
      return { node: button };
    });
    for (const r of view.roads) setText(this.rows.get(r.road)!.node, r.name);
    this.node.hidden = this.rim.hidden && view.roads.length === 0;
  }
}
