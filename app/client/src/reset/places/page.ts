// A place's page (SC32), one for every place: its picture, the line that reaches it, its stores and counts, the
// answers that can still be changed there, who is there and its cards. One that is finished or shut says what it became and keeps what happened (SC33).
import { el, keyed, only, place as put, rekey, setText } from "../../ui/dom";
import { Stores } from "../head/stores";
import { placeOf } from "../head/storeorder";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { wide } from "../frame/scroll";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { storesListed } from "../shell/parts";
import { CardRow } from "../work/card";
import { counter } from "../work/count";
import { othersWaiting, type Card } from "../work/facts";
import { Looked } from "../work/looked";
import { Looking } from "./looking";
import { personRow, type PersonRow } from "./person";
import { SkillList } from "./skills";
import { TOWN } from "./town";
import { Townsfolk } from "./townsfolk";

const TICK_MS = 30_000;

type Place = View["places"][number];
type Word = "way_there" | "past_here" | "here" | "stores_here" | "others_jobs" | "work_here" | "decided_here";

interface Section { box: HTMLElement; body: HTMLElement; word: Word; head: HTMLElement }

function section(word: Word): Section {
  const box = el("section", `place-part ${word}`);
  const head = el("h2", "group-title");
  const body = el("div");
  box.append(head, body);
  return { box, body, word, head };
}

/** `toDay` opens the mix editor on somebody's day, where the page stands somewhere that can show it. */
type PlaceTab = Screen & { showSkill(id: string): void; showWork(): void; showPerson(person: string): void; showCard(card: string): void; fresh(view: View, up: boolean): number };

export function placePage(ctx: ScreenContext, id: string, toDay?: (owner: string, mix?: string, made?: (mix: string) => void) => void): PlaceTab {
  return new PlacePage(ctx, id, toDay);
}

class PlacePage implements Screen {
  readonly node = el("div", "place-page");
  private readonly title = el("h1", "screen-title");
  private readonly became = el("p", "place-became");
  private readonly picture: Looking;
  private readonly counts = el("ul", "place-counts");
  private readonly way = section("way_there");
  private readonly past = section("past_here");
  private readonly people = section("here");
  private readonly stores = section("stores_here");
  private readonly others = section("others_jobs");
  private readonly cards = section("work_here");
  private readonly decided = section("decided_here");
  private readonly storeList: Stores;
  private readonly othersList = el("ul", "card-list");
  private readonly cardList = el("ul", "card-list");
  private readonly looked: Looked;
  private rows = new Map<string, CardRow>();
  private answered = new Map<string, Decided>();
  private readonly list = el("ul", "place-people");
  private readonly nobody = el("p", "nobody");
  private there = new Map<string, PersonRow>();
  private shown: View | null = null;
  private readonly count: (view: View) => void;
  private readonly townsfolk: Townsfolk | null;
  private readonly skills: SkillList | null;

  constructor(private readonly ctx: ScreenContext, readonly place: string, toDay?: (owner: string, mix?: string, made?: (mix: string) => void) => void) {
    this.picture = new Looking(ctx);
    this.count = counter(ctx, () => { if (this.node.isConnected && this.shown) this.draw(this.shown); });
    this.storeList = new Stores(ctx);
    this.looked = new Looked(ctx);
    this.townsfolk = place === TOWN ? new Townsfolk(ctx, TOWN, toDay) : null;
    this.skills = place === TOWN ? new SkillList(ctx) : null;
    this.stores.body.append(this.storeList.node);
    this.others.body.append(this.othersList);
    this.cards.body.append(this.cardList);
    this.node.append(this.title, this.became, this.others.box, this.picture.node, this.way.box, this.past.box, this.stores.box, this.counts,
      ...(this.skills ? [this.people.box, this.skills.node, this.decided.box] : [this.decided.box, this.people.box]), this.cards.box);
    window.setTimeout(this.tick, TICK_MS);
  }

  left(): void {
    this.looked.left();
    this.storeList.left();
  }

  showSkill(id: string): void {
    this.skills?.show(id);
  }

  showWork(): void {
    this.cards.box.scrollIntoView({ block: "start" });
  }

  showPerson(person: string): void {
    this.townsfolk?.show(person);
  }

  showCard(card: string): void {
    this.rows.get(card)?.bring();
  }

  /** How many of the jobs for others are still to be looked at (the Town tab's number). */
  fresh(view: View, up: boolean): number {
    if (!up) this.looked.takeClosed(othersWaiting(view), view.opened !== null);
    return this.looked.fresh((card) => view.others_jobs.includes(card));
  }

  draw(view: View): void {
    this.shown = view;
    const { ctx, place: id } = this;
    const at = view.places.find((p) => p.place === id);
    this.drawHead(view, at);
    this.drawPeople(view, at);
    const held = storesListed(view).filter((s) => id === TOWN || placeOf(s) === id);
    this.storeList.draw(view, held);
    this.part(this.stores, held.length > 0);
    this.stores.head.hidden = new Set(held.map(placeOf)).size > 1;   // the places' own names stand instead
    this.skills?.draw(view);
    this.counts.replaceChildren(...(at?.counts ?? []).map((t) => el("li", "", t)));
    this.counts.hidden = this.counts.childElementCount === 0;
    this.drawCards(view);
    this.count(view);
    const open = changeableOn(view, { place: id });
    this.answered = decidedRows(ctx, open, this.answered);
    only(this.decided.body, Array.from(this.answered.values(), (r) => r.node));
    this.part(this.decided, open.length > 0);
    const listed = !wide() || this.node.closest(".places-tab") !== null;   // css/frame.css hides them on the others
    ctx.fresh.openAll([[id, at?.new ?? false], ...(listed ? this.storeList.inSight(held) : []).map((s) => [s.store, s.new] as const)]);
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
      this.people.head.hidden = true;   // the list's own head has the title, with its search beside it
      return;
    }
    const there = view.people.filter((p) => p.at_place?.id === this.place);
    this.there = keyed(this.list, there, (p) => p.person, this.there, () => personRow(this.ctx));
    for (const p of there) this.there.get(p.person)!.draw(view, p);
    setText(this.nobody, this.ctx.word("nobody_here"));
    only(this.people.body, [there.length > 0 ? this.list : this.nobody]);
    this.part(this.people, there.length > 0 || !at?.became);
  }

  /** Town has over its page the jobs for others that wait, wherever they stand (SC72). Its own list has those that send a party,
     * the other jobs of others, and those that only hold a setting: the rest of its cards are on the work page. */
  private drawCards(view: View): void {
    const { looked } = this;
    const waiting = this.place === TOWN ? othersWaiting(view) : [];
    const here = view.cards.filter((c) => c.at_place?.id === this.place && !waiting.includes(c)
      && (this.place !== TOWN || c.most > 0 || c.theirs !== null || c.group === null && c.settings.length > 0));
    const mine = [...waiting, ...here];
    // a dialog taken off the page tells nobody it closed, and its layer would swallow the next Back
    for (const [id, row] of this.rows) if (!mine.some((c) => c.card === id)) row.shut();
    const next = rekey(mine, (c) => c.card, this.rows, (c) => new CardRow(this.ctx, looked, c.card, this.place));
    for (const [key, row] of this.rows) if (!next.has(key)) looked.drop(row.top);
    for (const [key, row] of next) if (!this.rows.has(key)) looked.follow(row.top);
    this.rows = next;
    looked.take(mine, view.opened !== null);
    const node = (c: Card) => next.get(c.card)!.node;
    put(this.othersList, waiting.map(node));
    put(this.cardList, here.map(node));
    const placed = new Set(waiting.map((c) => c.at_place?.id)).size > 1;   // as on Tasks: named where they stand in more than one
    for (const c of mine) next.get(c.card)!.draw(c, view, placed && waiting.includes(c));
    this.part(this.others, waiting.length > 0);
    this.part(this.cards, here.length > 0);
  }

  private readonly tick = (): void => {
    window.setTimeout(this.tick, TICK_MS);
    if (this.node.isConnected && this.shown) this.draw(this.shown);
  };
}
