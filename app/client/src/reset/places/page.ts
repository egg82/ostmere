// A place's page (SC32), one for every place: its picture, the line that reaches it, who is there, its stores and counts, its
// cards and the answers that can still be changed there. One that is finished says what it became and keeps what happened (SC33).
import { el, keyed, place, rekey, setText } from "../../ui/dom";
import { StoreGroup } from "../head/stores";
import { changeableCard, changeableOn } from "../questions/changeable";
import { face } from "../scene/face";
import { Pictured } from "../scene/picture";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { CardRow } from "../work/card";
import { Looked } from "../work/looked";

/** The id the town's page goes by. */
export const TOWN = "town";
const TICK_MS = 30_000;

type Place = View["places"][number];
type Person = View["people"][number];

/** `toDay` opens the mix editor on somebody's day, where the page stands somewhere that can show it. */
export function placePage(ctx: ScreenContext, id: string, toDay?: (owner: string) => void): Screen {
  const node = el("div", "place-page");
  const title = el("h1", "screen-title");
  const became = el("p", "place-became");
  const picture = new Pictured(ctx.art);
  const way = section("way_there"), days = el("div", "place-days"), past = section("past_here"), people = section("here");
  const stores = section("stores_here"), counts = el("ul", "place-counts"), cards = section("work_here"), decided = section("decided_here");
  const storeGroup = new StoreGroup(ctx);
  const cardList = el("ul", "card-list");
  const looked = new Looked(ctx);
  let rows = new Map<string, CardRow>();
  let buttons = new Map<string, { node: HTMLButtonElement }>();
  let shown: View | null = null;
  stores.body.className = "stores-panel";
  stores.body.append(storeGroup.node);
  cards.body.append(cardList);
  node.append(title, became, picture.node, way.box, days, past.box, people.box, stores.box, counts, cards.box, decided.box);

  function section(word: "way_there" | "past_here" | "here" | "stores_here" | "work_here" | "decided_here") {
    const box = el("section", `place-part ${word}`);
    const head = el("h2", "group-title");
    const body = el("div");
    box.append(head, body);
    return { box, body, name: (): void => { setText(head, ctx.word(`heading/${word}`)); } };
  }

  function part(s: ReturnType<typeof section>, has: boolean): void {
    s.name();
    s.box.hidden = !has;
  }

  function drawHead(view: View, at: Place | undefined): void {
    setText(title, id === TOWN ? view.town : at?.name ?? "");
    if (at && ctx.fresh.marked(id, at.new)) title.append(" ", el("span", "news", ctx.word("new")));
    setText(became, at?.became ?? "");
    became.hidden = !at?.became;
    const drawn = id === TOWN ? view.picture : at?.picture ?? null;
    picture.node.hidden = drawn === null;
    if (drawn) picture.draw(drawn, ctx.word(drawn.light));
    way.body.replaceChildren(el("p", "", at?.reached ?? ""));
    part(way, !!at?.reached);
    past.body.replaceChildren(...(at?.past ?? []).map((t) => el("p", "", t)));
    part(past, (at?.past.length ?? 0) > 0);
  }

  /** The other people's days, a tap from the town (SC1). */
  function drawDays(view: View): void {
    const others = toDay ? view.days.slice(1) : [];
    buttons = keyed(days, others, (d) => d.owner, buttons, (d) => {
      const button = el("button", "quiet-button to-person");
      button.type = "button";
      button.dataset["owner"] = d.owner;
      button.addEventListener("click", () => { toDay?.(d.owner); });
      return { node: button };
    });
    for (const d of others) setText(buttons.get(d.owner)!.node, ctx.word("day_of", { person: d.name }));
    days.hidden = others.length === 0;
  }

  function personRow(view: View, p: Person): HTMLElement {
    const row = el("li", "place-person");
    const said = el("div", "person-said");
    said.append(el("span", "person-name", p.name), " ", el("span", "person-doing", p.doing));
    if (p.kept !== null) said.append(el("span", "person-kept", p.kept));
    row.append(face(ctx.art, p.person, p.face, p.name), said, ...changeableOn(view, { person: p.person }).map((c) => changeableCard(ctx, c)));
    return row;
  }

  function drawCards(view: View): void {
    const mine = view.cards.filter((c) => c.at_place.id === id);
    const next = rekey(mine, (c) => c.card, rows, (c) => new CardRow(ctx, looked, c.card));
    for (const [key, row] of rows) if (!next.has(key)) looked.drop(row.head);
    for (const [key, row] of next) if (!rows.has(key)) looked.follow(row.head);
    rows = next;
    looked.take(mine);
    place(cardList, mine.map((c) => rows.get(c.card)!.node));
    for (const c of mine) rows.get(c.card)!.draw(c, view);
    part(cards, mine.length > 0);
  }

  function draw(view: View): void {
    shown = view;
    const at = view.places.find((p) => p.place === id);
    drawHead(view, at);
    drawDays(view);
    const there = view.people.filter((p) => p.at_place?.id === id);
    const list = el("ul", "place-people");
    list.append(...there.map((p) => personRow(view, p)));
    people.body.replaceChildren(there.length > 0 ? list : el("p", "nobody", ctx.word("nobody_here")));
    part(people, there.length > 0 || !at?.became);
    const held = view.stores.filter((s) => (s.at_place?.id ?? TOWN) === id);
    storeGroup.draw("", false, held);
    part(stores, held.length > 0);
    counts.replaceChildren(...(at?.counts ?? []).map((t) => el("li", "", t)));
    counts.hidden = counts.childElementCount === 0;
    drawCards(view);
    const open = changeableOn(view, { place: id });
    decided.body.replaceChildren(...open.map((c) => changeableCard(ctx, c)));
    part(decided, open.length > 0);
    if (at) ctx.fresh.open(id, at.new);
  }

  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) draw(shown);
  };
  window.setTimeout(tick, TICK_MS);
  return { node, draw, left: () => looked.left() };
}
