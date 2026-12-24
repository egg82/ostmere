// Today's desktop frame (docs/design/opening-screen/layout.md, css/desktop-frame.css) with the new game's parts in it: the rail (tabs,
// skills, foot), the middle (goal, needs, camp level, picture, strip, stores) and the panel, where every screen stands. The middle is
// the place the player looks at: the town, until a place's page is open. Under 1024 px it is one column (css/frame.css).
import { el } from "../../ui/dom";
import { LOW_UNDER_SCENE, RAIL } from "../../ui/layout";
import { StoreGroup } from "../head/stores";
import { Looking } from "../places/looking";
import { SkillList } from "../places/skills";
import { TOWN } from "../places/town";
import { storesShown } from "./parts";
import type { ScreenContext, View } from "./screen";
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
  private controls: HTMLElement[] = [];
  private screen: HTMLElement | null = null;
  private scene: HTMLElement | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.strip = new Strip(ctx);
    this.picture = new Looking(ctx);
    this.stores = new StoreGroup(ctx);
    this.skills = new SkillList(ctx);
    this.box.append(this.picture.node);
    this.low.append(this.stores.node);
    this.stage.append(this.head, this.box);
    this.left.append(this.stage, this.strip.node, this.low);
    this.node.append(this.rail, this.left, this.panel);
    window.matchMedia(RAIL).addEventListener("change", () => { this.seat(); this.ctx.done(); });
  }

  /** Where the head's parts go: the goal, what stands over the picture, and what stands over the cards. */
  fill(goal: HTMLElement, over: readonly HTMLElement[], top: readonly HTMLElement[]): void {
    this.left.prepend(goal);
    this.head.append(...over);
    this.panel.prepend(...top);
  }

  /** The home screen's tabs and foot. They stay while another screen is up. */
  control(tabs: HTMLElement, foot: HTMLElement): void {
    for (const node of this.controls) node.remove();
    this.controls = [tabs, foot];
    this.seat();
  }

  private seat(): void {
    const [tabs, foot] = this.controls;
    if (!tabs || !foot) return;
    if (wide()) this.rail.append(tabs, this.skills.node, foot);
    else this.panel.append(foot, tabs);
  }

  /** Puts this screen in the panel. */
  mount(node: HTMLElement): void {
    if (this.screen?.parentNode === this.panel) this.screen.replaceWith(node);
    else this.panel.insertBefore(node, this.controls.find((c) => c.parentNode === this.panel) ?? null);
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
    if (node && !wide()) this.screen?.remove();   // in one column a scene has the page
    this.node.classList.toggle("telling", node !== null);
    for (const part of [this.rail, this.panel]) part.inert = node !== null;
  }

  /** `place`: whose page is open over the tabs. Undefined: none is. `home`: nothing is over them. */
  draw(view: View, home: boolean, place: string = TOWN): void {
    const tab = home && !this.telling ? this.ctx.visited.tab ?? "work" : "work";
    this.node.dataset["tab"] = WIDE_TABS.includes(tab) ? tab : "cards";   // as today's stylesheet names them
    this.drawBeside(view, place);
    // in one column the strip is the opening's room over the cards
    this.strip.node.hidden = !wide() && (tab !== "work" || !home || view.opened === null);
    this.strip.draw(view, !WIDE_TABS.includes(tab));
  }

  /** What only a wide page has room for. A place's page shows the same where it doesn't. */
  private drawBeside(view: View, place: string): void {
    if (!wide()) return;
    const picture = place === TOWN ? view.picture : view.places.find((p) => p.place === place)?.picture ?? null;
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
