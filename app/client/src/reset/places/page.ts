// A place's page (SC32), one for every place: its picture, the line that reaches it, who is there, its stores and counts, its
// cards and the answers that can still be changed there. One that is finished says what it became and keeps what happened (SC33).
import { el, keyed, place as put, rekey, setText } from "../../ui/dom";
import { phone } from "../frame/scroll";
import { StoreGroup } from "../head/stores";
import { dayName } from "../mixes/entry";
import { partOpen } from "../shell/parts";
import { changeableCard, changeableOn } from "../questions/changeable";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { CardRow } from "../work/card";
import { Looked } from "../work/looked";
import { Still } from "../work/press";
import { Looking } from "./looking";
import { personRow } from "./person";
import { SkillList } from "./skills";
import { TOWN } from "./town";
import { Townsfolk } from "./townsfolk";

const TICK_MS = 30_000;

type Place = View["places"][number];
type Word = "way_there" | "past_here" | "here" | "stores_here" | "work_here" | "decided_here";

interface Section { box: HTMLElement; body: HTMLElement; word: Word; head: HTMLElement }

function section(word: Word): Section {
  const box = el("section", `place-part ${word}`);
  const head = el("h2", "group-title");
  const body = el("div");
  box.append(head, body);
  return { box, body, word, head };
}

/** `toDay` opens the mix editor on somebody's day, where the page stands somewhere that can show it. */
export function placePage(ctx: ScreenContext, id: string, toDay?: (owner: string) => void): Screen & { showSkill(id: string): void } {
  return new PlacePage(ctx, id, toDay);
}

class PlacePage implements Screen {
  readonly node = el("div", "place-page");
  private readonly title = el("h1", "screen-title");
  private readonly became = el("p", "place-became");
  private readonly picture: Looking;
  private readonly days = el("div", "place-days");
  private readonly counts = el("ul", "place-counts");
  private readonly way = section("way_there");
  private readonly past = section("past_here");
  private readonly people = section("here");
  private readonly stores = section("stores_here");
  private readonly cards = section("work_here");
  private readonly decided = section("decided_here");
  private readonly storeGroup: StoreGroup;
  private readonly cardList = el("ul", "card-list");
  private readonly looked: Looked;
  private rows = new Map<string, CardRow>();
  private buttons = new Map<string, { node: HTMLButtonElement }>();
  private shown: View | null = null;
  private readonly still: Still;
  private readonly townsfolk: Townsfolk | null;
  private readonly skills: SkillList | null;

  constructor(private readonly ctx: ScreenContext, readonly place: string, private readonly toDay?: (owner: string) => void) {
    this.picture = new Looking(ctx);
    this.storeGroup = new StoreGroup(ctx);
    this.looked = new Looked(ctx);
    this.still = new Still(ctx.press, () => { if (this.shown) this.drawDays(this.shown); });
    this.townsfolk = place === TOWN ? new Townsfolk(ctx, TOWN) : null;
    this.skills = place === TOWN ? new SkillList(ctx) : null;
    this.stores.body.className = "stores-panel";
    this.stores.body.append(this.storeGroup.node);
    this.cards.body.append(this.cardList);
    this.node.append(this.title, this.became, this.picture.node, this.way.box, this.days, this.past.box, this.people.box,
      this.stores.box, this.counts, this.cards.box, this.decided.box);
    if (this.skills) this.stores.box.after(...(phone() ? [this.people.box] : []), this.skills.node);
    window.setTimeout(this.tick, TICK_MS);
  }

  left(): void {
    this.looked.left();
    this.storeGroup.left();
  }

  showSkill(id: string): void {
    this.skills?.show(id);
  }

  draw(view: View): void {
    this.shown = view;
    const { ctx, place: id } = this;
    const at = view.places.find((p) => p.place === id);
    this.drawHead(view, at);
    this.drawDays(view);
    this.drawPeople(view, at);
    const held = view.stores.filter((s) => (s.at_place?.id ?? TOWN) === id);
    this.storeGroup.draw("", false, held, view);
    this.part(this.stores, held.length > 0);
    this.skills?.draw(view);
    this.counts.replaceChildren(...(at?.counts ?? []).map((t) => el("li", "", t)));
    this.counts.hidden = this.counts.childElementCount === 0;
    this.drawCards(view);
    const open = changeableOn(view, { place: id });
    this.decided.body.replaceChildren(...open.map((c) => changeableCard(ctx, c)));
    this.part(this.decided, open.length > 0);
    ctx.fresh.openAll([[id, at?.new ?? false], ...held.map((s) => [s.store, s.new] as const)]);
  }

  private part(s: Section, has: boolean): void {
    setText(s.head, this.ctx.word(`heading/${s.word}`));
    s.box.hidden = !has;
  }

  private drawHead(view: View, at: Place | undefined): void {
    const { ctx, place: id, way, past } = this;
    setText(this.title, id === TOWN ? view.town : at?.name ?? "");
    if (at && ctx.fresh.marked(id, at.new)) this.title.append(" ", el("span", "news", ctx.word("new_entry")));
    setText(this.became, at?.became ?? "");
    this.became.hidden = !at?.became;
    const drawn = id === TOWN ? view.picture : at?.picture ?? null;
    this.picture.node.hidden = drawn === null;
    if (drawn) this.picture.draw(view, drawn);
    if (drawn && id === TOWN) ctx.fresh.town(drawn.figures.map((f) => f.person));
    way.body.replaceChildren(el("p", "", at?.reached ?? ""));
    this.part(way, !!at?.reached);
    past.body.replaceChildren(...(at?.past ?? []).map((t) => el("p", "", t)));
    this.part(past, (at?.past.length ?? 0) > 0);
  }

  private drawPeople(view: View, at: Place | undefined): void {
    if (this.townsfolk) {
      if (!this.townsfolk.node.parentNode) this.people.body.replaceChildren(this.townsfolk.node);
      this.townsfolk.draw(view);
      this.part(this.people, view.people.length > 0);
      return;
    }
    const there = view.people.filter((p) => p.at_place?.id === this.place);
    const list = el("ul", "place-people");
    list.append(...there.map((p) => personRow(this.ctx, view, p)));
    this.people.body.replaceChildren(there.length > 0 ? list : el("p", "nobody", this.ctx.word("nobody_here")));
    this.part(this.people, there.length > 0 || !at?.became);
  }

  /** The other people's days, a tap from the town (SC1). */
  private drawDays(view: View): void {
    const others = this.toDay && partOpen(view, "mix") ? view.days.slice(1) : [];
    this.buttons = keyed(this.days, others, (d) => d.owner, this.buttons, (d) => {
      const button = el("button", "quiet-button to-person");
      button.type = "button";
      button.dataset["owner"] = d.owner;
      button.addEventListener("click", () => { this.toDay?.(d.owner); });
      return { node: button };
    });
    const food = this.still.say(new Map(others.map((d) => [d.owner, d.doing ?? ""])));
    for (const d of others) {
      const node = this.buttons.get(d.owner)!.node, said = food.get(d.owner)!;
      const shape = JSON.stringify([dayName(this.ctx, d), said]);
      if (node.dataset["shape"] === shape) continue;
      node.dataset["shape"] = shape;
      node.replaceChildren(dayName(this.ctx, d), ...(said ? [el("span", "person-does", said)] : []));
    }
    this.days.hidden = others.length === 0;
  }

  private drawCards(view: View): void {
    const { looked } = this;
    const mine = view.cards.filter((c) => c.at_place?.id === this.place);
    const next = rekey(mine, (c) => c.card, this.rows, (c) => new CardRow(this.ctx, looked, c.card, this.place));
    for (const [key, row] of this.rows) if (!next.has(key)) looked.drop(row.top);
    for (const [key, row] of next) if (!this.rows.has(key)) looked.follow(row.top);
    this.rows = next;
    looked.take(mine, view.opened !== null);
    put(this.cardList, mine.map((c) => next.get(c.card)!.node));
    for (const c of mine) next.get(c.card)!.draw(c, view);
    this.part(this.cards, mine.length > 0);
  }

  private readonly tick = (): void => {
    window.setTimeout(this.tick, TICK_MS);
    if (this.node.isConnected && this.shown) this.draw(this.shown);
  };
}
