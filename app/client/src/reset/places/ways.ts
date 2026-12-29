// From the map to the Rim screen (SC36) and to each road's page (SC35), for those that have opened.
import { el, keyed, only, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View, Where } from "../shell/screen";
import { opens } from "../sound/press";

export class Ways {
  readonly node = el("nav", "map-ways");
  private readonly rim = el("button", "quiet-button to-rim");
  /** Roads with no forecast stand over the heading, each with what tells it from the place of its name. */
  private readonly worded = el("div", "road-list worded");
  private readonly head = el("h2", "group-title");
  private readonly roads = el("div", "road-list forecast");
  private rows = new Map<string, { node: HTMLButtonElement }>();
  private wordedRows = new Map<string, { node: HTMLButtonElement }>();

  constructor(private readonly ctx: ScreenContext) {
    this.rim.type = "button";
    this.to(this.rim, { page: "rim", id: "rim" });
    this.node.append(this.rim, this.worded, this.head, this.roads);
  }

  private to(button: HTMLElement, where: Where): void {
  opens(button);
    button.addEventListener("click", () => { tapFeedback(); this.ctx.goTo(where); });
  }

  private row(road: string): { node: HTMLButtonElement } {
    const button = el("button", "place-row road-row");
    button.type = "button";
    button.dataset["road"] = road;
    this.to(button, { page: "road", id: road });
    return { node: button };
  }

  draw(view: View): void {
    const { ctx } = this;
    this.rim.hidden = view.needs.length === 0;
    if (!this.rim.hidden) {
      setText(this.rim, ctx.word("heading/rim"));
      const opened = view.screens.find((s) => s.screen === "needs");
      if (opened && ctx.fresh.marked("needs", opened.new)) this.rim.append(" ", el("span", "news", ctx.word("new_entry")));
    }
    const forecast = view.roads.filter((r) => r.forecast), worded = view.roads.filter((r) => !r.forecast);
    this.head.hidden = forecast.length === 0;
    if (!this.head.hidden) setText(this.head, ctx.word("heading/next_raid"));
    this.rows = keyed(this.roads, forecast, (r) => r.road, this.rows, (r) => this.row(r.road));
    for (const r of forecast) setText(this.rows.get(r.road)!.node, r.name);
    this.wordedRows = keyed(this.worded, worded, (r) => r.road, this.wordedRows, (r) => this.row(r.road));
    for (const r of worded) {
      const what = r.posted[0] ?? r.settings[0]?.name;
      only(this.wordedRows.get(r.road)!.node, [el("span", "road-name", r.name), ...(what ? [el("span", "road-what", what)] : [])]);
    }
    this.node.hidden = this.rim.hidden && view.roads.length === 0;
  }
}
