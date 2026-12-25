// Today's desktop frame (docs/design/opening-screen/layout.md, css/desktop-frame.css) with the new game's parts in it: the rail (tabs,
// skills, foot), the middle (goal, needs, camp level, picture, strip, stores) and the panel, where every screen stands. The middle is
// the place the player looks at: the town, until a place's page is open. Under 1024 px it is one column (css/frame.css), and on a phone
// the room goes to the work (css/phone.css): the strip is pinned over the cards, and "Something new" is under the last of them.
import { el } from "../../ui/dom";
import { LOW_UNDER_SCENE, RAIL, UPRIGHT } from "../../ui/layout";
import { bringRow, Stores } from "../head/stores";
import { Looking } from "../places/looking";
import { SkillList } from "../places/skills";
import { TOWN } from "../places/town";
import { pastWith } from "../scene/play";
import { storesShown } from "../shell/parts";
import { placeOf } from "../head/storeorder";
import type { ScreenContext, View } from "../shell/screen";
import { Talk } from "../talk/talk";
import { phone, wide } from "./scroll";
import { Strip } from "./strip";

/** The tabs that take the middle too. */
const WIDE_TABS: readonly string[] = ["map", "book"];
/** The tabs that have the strip on a phone (SC77). */
const STRIP_TABS: readonly string[] = ["work", "town"];

export class Frame {
  readonly node = el("div", "game");
  readonly strip: Strip;
  readonly talk: Talk;
  private readonly rail = el("div", "rail");
  private readonly left = el("div", "left");
  private readonly head = el("div", "scene-head");
  private readonly stage = el("div", "stage");
  private readonly box = el("div", "scene-box");
  private readonly low = el("div", "low");
  private readonly panel = el("div", "panel");
  private readonly picture: Looking;
  private readonly stores: Stores;
  private readonly skills: SkillList;
  /** The home screen, with its tabs and its foot. They are in it in one column, and in the rail on a wide page. */
  private home: { node: HTMLElement; page: HTMLElement; tabs: HTMLElement; foot: HTMLElement } | null = null;
  /** The countdown: over the screen, and on a phone under the last card. */
  private coming: HTMLElement = el("p");
  private screen: HTMLElement | null = null;
  /** What the work tab puts over the head's parts, on a wide page. It is up with that tab alone. */
  readonly lead = el("div", "panel-lead");
  private scene: HTMLElement | null = null;
  /** Whose picture is up in the middle, once one has been drawn. */
  private place: string | null = null;
  /** The tab and the place that the stores under the picture were last drawn beside. */
  private at = "";
  /** The newest view. The strip is drawn from it when the rest of the page still stands at the one before (shell.ts). */
  private newest: View | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.strip = new Strip(ctx, this.node);
    this.talk = new Talk(ctx, this.strip);
    this.picture = new Looking(ctx);
    this.stores = new Stores(ctx, true);
    this.skills = new SkillList(ctx);
    this.box.append(this.picture.node);
    this.low.append(this.stores.node);
    this.stage.append(this.head);
    this.left.append(this.stage);
    this.node.append(this.left, this.panel);
    this.stand();
    for (const shape of [RAIL, UPRIGHT]) window.matchMedia(shape).addEventListener("change", () => { this.stand(); this.ctx.done(); });
  }

  /** Where the head's parts go: the goal, what stands over the picture, the countdown, and what stands over the cards. */
  fill(goal: HTMLElement, over: readonly HTMLElement[], coming: HTMLElement, top: readonly HTMLElement[]): void {
    this.left.prepend(goal);
    this.head.append(...over);
    this.coming = coming;
    this.panel.prepend(this.lead, coming, ...top);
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
    if (phone()) { if (up && page.nextSibling !== this.coming) page.after(this.coming); }
    else if (this.coming.parentNode !== this.panel) this.panel.prepend(this.coming);
    const at = wide() ? this.rail : up ? node : null;
    if (at === tabs.parentNode) return;
    if (at === this.rail) at.append(tabs, this.skills.node, foot);
    else if (at) { (phone() ? this.coming : page).after(foot); at.append(tabs); }
  }

  /** Puts this screen in the panel. */
  mount(node: HTMLElement): void {
    if (this.screen?.parentNode === this.panel) this.screen.replaceWith(node);
    else this.panel.append(node);
    this.screen = node;
  }

  get hasRail(): boolean {
    return wide();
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
    const tab = home && !this.telling ? this.ctx.visited.tab ?? "work" : "work";
    this.node.dataset["tab"] = WIDE_TABS.includes(tab) ? tab : "cards";   // as today's stylesheet names them
    this.lead.hidden = !home || tab !== "work";
    this.drawBeside(view, place, tab);
    this.node.dataset["over"] = home && !this.telling ? tab : "";
    // in one column the strip is the opening's room over the cards, and a phone has it after that too
    const here = home && (phone() ? STRIP_TABS.includes(tab) : tab === "work" && view.opened !== null);
    this.strip.node.hidden = !wide() && !here;
    if (this.telling) this.strip.covers();
    else this.strip.draw(this.newest ?? view, phone() ? here : !WIDE_TABS.includes(tab));
    this.talk.draw(view, this.telling);
  }

  /** Says this view's scene in the strip, if it is a short one. The strip's room is what the picture and the stores leave. */
  say(view: View, past: Set<string>): void {
    this.newest = view;
    if (this.place === null) this.drawBeside(view, TOWN, null);
    this.strip.take(view, past, this.drawing(view));
  }

  /** What the player will have gone past once the strip has said what it can of this view. */
  saidWith(view: View, past: ReadonlySet<string>): ReadonlySet<string> {
    const short = this.strip.short(view, past, this.drawing(view));
    return short ? pastWith(past, short) : past;
  }

  private drawing(view: View): string | null {
    return this.pictureOf(view, this.place ?? TOWN)?.drawing ?? null;
  }

  private pictureOf(view: View, place: string): View["picture"] | null {
    return place === TOWN ? view.picture : view.places.find((p) => p.place === place)?.picture ?? null;
  }

  /** What only a wide page has room for. A place's page shows the same where it doesn't. `tab`: null before any is up. */
  private drawBeside(view: View, place: string, tab: string | null): void {
    if (!wide()) return;
    this.place = place;
    const picture = this.pictureOf(view, place);
    this.box.hidden = picture === null;
    if (picture) this.picture.draw(view, picture);
    // the town's page has every place's, each under its name; a place's has its own
    const held = storesShown(view).filter((s) => place === TOWN || placeOf(s) === place);
    this.low.hidden = held.length === 0;
    const at = `${tab}/${place}`;
    if (at !== this.at) { this.at = at; this.stores.left(); }
    this.stores.draw(view, held);
    // in front of the player, so each is New until another tab or place is up
    if (tab !== null && !WIDE_TABS.includes(tab) && !this.telling && window.matchMedia(LOW_UNDER_SCENE).matches) this.ctx.fresh.openAll(held.map((s) => [s.store, s.new]));
    this.skills.draw(view);
  }

  /** Brings this store on screen where the page on it lists them, and answers whether it does. */
  toStore(id: string): boolean {
    const listed = window.matchMedia(LOW_UNDER_SCENE).matches ? this.low : phone() && this.node.dataset["over"] === "town" ? this.screen : null;
    return listed ? bringRow(listed, id) : false;
  }

  /** Where what scrolls begins on a phone: under the strip, or under `goal` where there is none. */
  pinned(goal: HTMLElement): number {
    return Math.max(0, (this.strip.node.hidden ? goal : this.strip.node).getBoundingClientRect().bottom);
  }

  /** The same for a skill in the rail. */
  toSkill(id: string): boolean {
    if (wide()) this.skills.show(id);
    return wide();
  }
}
