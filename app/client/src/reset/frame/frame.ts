// Today's desktop frame (docs/design/opening-screen/layout.md, css/desktop-frame.css) with the new game's parts in it: the rail (tabs,
// skills, foot), the middle (goal, needs, camp level, picture, strip, stores) and the panel, where every screen stands. The middle is
// the place the player looks at: the town, until a place's page is open. Under 1024 px it is one column (css/frame.css).
import { el } from "../../ui/dom";
import { LOW_UNDER_SCENE, RAIL } from "../../ui/layout";
import { StoreGroup } from "../head/stores";
import { Looking } from "../places/looking";
import { SkillList } from "../places/skills";
import { TOWN } from "../places/town";
import { storesShown } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { wide } from "./scroll";
import { Strip } from "./strip";

/** The tabs that take the middle too. */
const WIDE_TABS: readonly string[] = ["map", "book"];

export class Frame {
  readonly node = el("div", "game");
  readonly strip: Strip;
  private readonly rail = el("div", "rail");
  private readonly left = el("div", "left");
  private readonly head = el("div", "scene-head");
  private readonly stage = el("div", "stage");
  private readonly box = el("div", "scene-box");
  private readonly low = el("div", "low");
  private readonly panel = el("div", "panel");
  private readonly picture: Looking;
  private readonly stores: StoreGroup;
  private readonly skills: SkillList;
  /** The home screen, with its tabs and its foot. They are in it in one column, and in the rail on a wide page. */
  private home: { node: HTMLElement; page: HTMLElement; tabs: HTMLElement; foot: HTMLElement } | null = null;
  /** The part of the tab that is up which is over the rest of the panel, and the node it is in in one column. */
  private above: { node: HTMLElement; home: HTMLElement } | null = null;
  private screen: HTMLElement | null = null;
  private scene: HTMLElement | null = null;
  /** Whose picture is up in the middle, once one has been drawn. */
  private place: string | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.strip = new Strip(ctx, this.node);
    this.picture = new Looking(ctx);
    this.stores = new StoreGroup(ctx);
    this.skills = new SkillList(ctx);
    this.box.append(this.picture.node);
    this.low.append(this.stores.node);
    this.stage.append(this.head);
    this.left.append(this.stage);
    this.node.append(this.left, this.panel);
    this.stand();
    window.matchMedia(RAIL).addEventListener("change", () => { this.stand(); this.ctx.done(); });
  }

  /** Where the head's parts go: the goal, what stands over the picture, and what stands over the cards. */
  fill(goal: HTMLElement, over: readonly HTMLElement[], top: readonly HTMLElement[]): void {
    this.left.prepend(goal);
    this.head.append(...over);
    this.panel.prepend(...top);
  }

  /** The foot stands under `page`, the tabs last. */
  control(node: HTMLElement, page: HTMLElement, tabs: HTMLElement, foot: HTMLElement): void {
    this.home?.tabs.remove();
    this.home?.foot.remove();
    this.home = { node, page, tabs, foot };
  }

  /** The rail, the picture and the stores are a wide page's. In one column a scene has the page, and the screen under it goes. */
  private stand(): void {
    if (wide()) {
      this.stage.append(this.box);
      this.left.append(this.low);
      this.node.prepend(this.rail);
    } else for (const part of [this.rail, this.box, this.low]) part.remove();
    if (!wide() && this.scene) {
      this.screen?.remove();
      this.strip.node.remove();
      return;
    }
    if (this.screen && this.screen.parentNode !== this.panel) this.panel.append(this.screen);
    if (this.strip.node.parentNode !== this.left) this.stage.after(this.strip.node);
  }

  private seat(up: boolean): void {
    if (!this.home) return;
    const { node, page, tabs, foot } = this.home;
    const at = wide() ? this.rail : up ? node : null;
    if (at === tabs.parentNode) return;
    if (at === this.rail) at.append(tabs, this.skills.node, foot);
    else if (at) { page.after(foot); at.append(tabs); }
  }

  /** Puts this tab on the home screen's page. */
  show(page: HTMLElement, tab: { readonly node: HTMLElement; readonly above?: HTMLElement }): void {
    this.above?.node.remove();
    this.above = tab.above ? { node: tab.above, home: tab.node } : null;
    page.replaceChildren(tab.node);
  }

  private raise(home: boolean): void {
    if (!this.above) return;
    const { node } = this.above, at = wide() ? this.panel : this.above.home;
    if (node.parentNode !== at) at.prepend(node);
    if (!this.telling) node.hidden = wide() && !home;
  }

  /** Puts this screen in the panel. */
  mount(node: HTMLElement): void {
    if (this.screen?.parentNode === this.panel) this.screen.replaceWith(node);
    else this.panel.append(node);
    this.screen = node;
  }

  get telling(): boolean {
    return this.scene !== null;
  }

  /** A scene has the picture's column, and the rest of the page stands as it was, out of reach. Null: it is over. */
  tell(node: HTMLElement | null): void {
    this.scene?.remove();
    this.scene = node;
    if (node) this.left.append(node);
    this.stand();
    this.node.classList.toggle("telling", node !== null);
    for (const part of [this.rail, this.panel]) part.inert = node !== null;
  }

  /** `place`: whose page is open over the tabs. Undefined: none is. `home`: nothing is over them. */
  draw(view: View, home: boolean, place: string = TOWN): void {
    this.seat(home);
    this.raise(home);
    const tab = home && !this.telling ? this.ctx.visited.tab ?? "work" : "work";
    this.node.dataset["tab"] = WIDE_TABS.includes(tab) ? tab : "cards";   // as today's stylesheet names them
    this.drawBeside(view, place);
    // in one column the strip is the opening's room over the cards
    this.strip.node.hidden = !wide() && (tab !== "work" || !home || view.opened === null);
    if (!this.telling) this.strip.draw(view, !WIDE_TABS.includes(tab));
  }

  /** Says this view's scene in the strip, if it is a short one. The strip's room is what the picture and the stores leave. */
  say(view: View, past: Set<string>): void {
    if (this.place === null) this.drawBeside(view, TOWN);
    const picture = this.pictureOf(view, this.place ?? TOWN);
    this.strip.take(view, past, picture?.drawing ?? null);
  }

  private pictureOf(view: View, place: string): View["picture"] | null {
    return place === TOWN ? view.picture : view.places.find((p) => p.place === place)?.picture ?? null;
  }

  /** What only a wide page has room for. A place's page shows the same where it doesn't. */
  private drawBeside(view: View, place: string): void {
    if (!wide()) return;
    this.place = place;
    const picture = this.pictureOf(view, place);
    this.box.hidden = picture === null;
    if (picture) this.picture.draw(view, picture);
    const held = storesShown(view).filter((s) => (s.at_place?.id ?? TOWN) === place);
    this.low.hidden = held.length === 0;
    this.stores.draw("", false, held, view);
    this.skills.draw(view);
  }

  /** Brings this store on screen where the stores stand under the picture, and answers whether they do. */
  toStore(id: string): boolean {
    const row = window.matchMedia(LOW_UNDER_SCENE).matches ? this.low.querySelector(`[data-store="${id}"]`) : null;
    row?.scrollIntoView({ block: "nearest" });
    return row !== null;
  }

  /** The same for a skill in the rail. */
  toSkill(id: string): boolean {
    if (wide()) this.skills.show(id);
    return wide();
  }
}
