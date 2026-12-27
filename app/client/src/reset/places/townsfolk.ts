// The people on the town's page (SC72): who is in town and whose day the player sets wherever they are, grouped by the mix they are on,
// a head and one row of tiles each, and anybody at all by searching their name. A tap on a tile opens their sheet (sheet.ts); a head
// is a tap from its day.
// A pin is kept in this browser; the wire has no place for one.
import { el, only, rekey, place, setText } from "../../ui/dom";
import { shared } from "../mixes/facts";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { Still } from "../work/press";
import { PersonSheet } from "./sheet";
import { dayButton, fill, fillDay, TownsTile, type Day, type Person } from "./townsrow";

const KEY = "ostmere.reset.pins";
/** The groups of those in no crew, and of those on a mix of their own. No crew has either id. */
const NONE = "", OWN = "own_mix";

/** Over the groups, in this order. */
type Kind = "none" | "town" | "crew" | "own";
const ORDER: readonly Kind[] = ["none", "town", "crew", "own"];
interface Group { readonly key: string; readonly kind: Kind; readonly name: string | null; readonly people: Person[] }

/** The days of others that the player sets: each is a person's page, a crew's or a town mix's. */
const daysToSet = (view: View): Day[] => (partOpen(view, "mix") ? view.days.slice(1) : []);
/** Whose a day is on this page: a person's, a crew of one's being its person's, or a crew's or a town mix's. */
const rowOf = (day: Day): string => day.person ?? day.owner;

/** The group that this person is in: where `in_group` has them, and for who is out or not in town their crew. Until mixes are open
 *  there are only crews. A crew of one is nobody's head (SC72). */
function groupOf(view: View, p: Person): { key: string; kind: Kind; name: string | null } {
  const at = partOpen(view, "mix") ? p.in_group : null;
  const own = { key: OWN, kind: "own" as const, name: null }, none = { key: NONE, kind: "none" as const, name: null };
  if (at?.kind === "own_mix") return own;
  if (at?.kind === "town_mix") return { key: at.owner, kind: "town", name: at.name };
  const crew = at?.owner ?? p.in_crew?.id;
  const day = view.days.find((d) => d.owner === crew);
  if (day?.person === p.person) return at && day.active !== null ? own : none;
  return crew === undefined ? none : { key: crew, kind: "crew", name: at?.name ?? p.in_crew?.name ?? null };
}

/** The town mix or the crew that a day is, under its own name. */
const headOf = (day: Day): Omit<Group, "people"> => ({ key: day.owner, kind: day.kind === "town_mix" ? "town" : "crew", name: day.name });

/** What a head says: the group's name, and of a town mix what is set in none of it, or how much of what is set can't run. */
function headSaid(ctx: ScreenContext, view: View, day: Day): string[] {
  if (day.kind !== "town_mix") return [];
  const parts = view.mixes.find((m) => m.mix === (day.running ?? day.active))?.parts ?? [];
  if (parts.length === 0) return day.job === null ? [ctx.word("town_open")] : [];
  const idle = day.idle === null ? "0" : shared(day.idle);
  return idle === "0" ? [] : [`${ctx.word("idle")} ${idle}%`];
}

/** How many tiles one row of this list holds: 0 where nothing is laid out. */
function across(list: HTMLElement): number {
  const tracks = getComputedStyle(list).gridTemplateColumns;
  return tracks?.endsWith("px") ? tracks.split(" ").length : 0;
}

class Section {
  readonly node = el("section", "crew");
  private readonly head = el("h3", "crew-name");
  private button: HTMLButtonElement | null = null;
  readonly list = el("ul", "town-tiles");
  private readonly more = el("li", "town-tile");
  private readonly press = el("button", "person-more");
  /** Every tile of it is out. */
  private whole = false;

  constructor(private readonly redraw: () => void) {
    this.press.type = "button";
    this.press.addEventListener("click", () => {
      const first = Array.from(this.list.children).indexOf(this.more);
      this.whole = true;
      this.redraw();
      (this.list.children[first]?.children[0] as HTMLElement | undefined)?.focus();
    });
    this.more.append(this.press);
  }

  drawHead(ctx: ScreenContext, view: View, name: string | null, day: Day | undefined, open: (owner: string) => void): void {
    this.head.hidden = name === null;
    if (day) {
      this.button ??= dayButton(day.owner, open);
      const under = headSaid(ctx, view, day);
      fillDay(ctx, view, this.button, day, [day.name, under], () => {
        const said = el("span", "person-said", day.name);
        said.append(...under.map((line) => el("span", "person-at", line)));
        return [said];
      }, false);
      if (this.button.parentNode !== this.head) this.head.replaceChildren(this.button);
    } else setText(this.head, name ?? "");
    place(this.node, [this.head, this.list]);
  }

  /** One row, the last tile being how many more there are; the first `first` are always out. The list is on the page by now. */
  drawTiles(ctx: ScreenContext, tiles: HTMLElement[], first: number, all: boolean): void {
    const row = across(this.list), out = Math.max(row - 1, first);
    if (all || this.whole || row === 0 || tiles.length <= row || out >= tiles.length) { only(this.list, tiles); return; }
    const heard = el("span", "heard-only", ctx.word("more"));
    fill(this.press, [tiles.length - out, heard.textContent], () => [`+${tiles.length - out}`, heard]);
    only(this.list, [...tiles.slice(0, out), this.more]);
  }
}

export class Townsfolk {
  readonly node = el("div", "townsfolk");
  private readonly title = el("h2", "group-title");
  private readonly search = el("input", "people-search");
  private readonly list = el("div");
  private readonly nobody = el("p", "nobody");
  private readonly pins: Set<string>;
  private tiles = new Map<string, TownsTile>();
  private sections = new Map<string, Section>();
  private row = 0;
  private view: View | null = null;
  private readonly still: Still;
  private readonly sheet: PersonSheet;

  /** `toDay` opens the mix editor on somebody's day, where the page stands somewhere that can show it. `storage` is asked for on each
   *  use: even naming `localStorage` can throw. */
  constructor(private readonly ctx: ScreenContext, private readonly town: string, private readonly toDay?: (owner: string, mix?: string, made?: (mix: string) => void) => void,
    private readonly storage: () => Storage = () => localStorage) {
    this.still = new Still(ctx.press, () => this.say());
    this.sheet = new PersonSheet(ctx, (person) => { this.turn(person); }, () => this.say());
    this.pins = new Set(this.kept());
    this.search.type = "search";
    this.search.addEventListener("input", () => this.say());
    const head = el("div", "people-head");
    head.append(this.title, this.search);
    this.node.append(head, this.list, this.nobody);
    // how many tiles a row holds goes by the width and the text's size, and the page has neither until it is shown
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => {
      const list = this.list.querySelector<HTMLElement>(".town-tiles"), row = list ? across(list) : 0;
      if (row === this.row) return;
      this.row = row;
      this.say();
    }).observe(this.node);
  }

  draw(view: View): void {
    this.view = view;
    setText(this.title, this.ctx.word("heading/people"));
    const search = this.ctx.word("people_find");
    this.search.setAttribute("aria-label", search);
    this.search.setAttribute("placeholder", search);
    this.search.hidden = view.people.length < 2;
    this.say();
  }

  /** The days the player sets here, by whose they are. */
  /** Their sheet, whether or not their tile is among those shown. */
  show(person: string): void {
    this.sheet.open(person, this.node);
    this.say();
  }

  private days(view: View): Map<string, Day> {
    return new Map((this.toDay ? daysToSet(view) : []).map((d) => [rowOf(d), d]));
  }

  private say(): void {
    const { view } = this;
    if (!view) return;
    const days = this.days(view), typed = this.search.value.trim().toLowerCase();
    const shown = view.people.filter((p) => (typed === "" ? p.at_place?.id === this.town || this.pins.has(p.person) || days.has(p.person)
      : p.name.toLowerCase().includes(typed)));
    const groups = this.groups(view, shown, days, typed);
    const open = (owner: string): void => { this.toDay?.(owner); };
    const doing = this.still.say(new Map(shown.map((p) => [p.person, p.doing ?? ""])));
    this.sections = rekey(groups, (g) => g.key, this.sections, () => new Section(() => this.say()));
    this.tiles = rekey(shown, (p) => p.person, this.tiles, (p) => new TownsTile(this.ctx, p.person, () => { this.sheet.open(p.person, this.node); }));
    for (const g of groups) {
      const name = g.kind === "own" ? this.ctx.word("heading/own_mixes") : g.name;
      this.sections.get(g.key)!.drawHead(this.ctx, view, name, g.kind === "own" ? undefined : days.get(g.key), open);
    }
    place(this.list, groups.map((g) => this.sections.get(g.key)!.node));
    for (const g of groups) {
      for (const p of g.people) this.tiles.get(p.person)!.draw(view, p, g.kind === "own" ? days.get(p.person) : undefined);
      this.sections.get(g.key)!.drawTiles(this.ctx, g.people.map((p) => this.tiles.get(p.person)!.node), g.people.filter((p) => p.stands_idle).length, typed !== "");
    }
    setText(this.nobody, this.ctx.word("nobody_here"));
    this.nobody.hidden = groups.length > 0;
    const who = view.people.find((p) => p.person === this.sheet.person);
    if (who) {
      this.sheet.draw(view, who, { doing: doing.get(who.person) ?? who.doing ?? "", away: who.at_place?.id !== this.town,
        pinned: view.people.length < 2 ? null : this.pins.has(who.person) }, days.get(who.person), this.toDay);
    }
  }

  /** Each town mix and crew of several keeps its head with nobody in it. In a group the idle come first, then the pinned. */
  private groups(view: View, shown: readonly Person[], days: ReadonlyMap<string, Day>, typed: string): Group[] {
    const groups = new Map<string, Group>();
    const group = (of: Omit<Group, "people">): Group => {
      const g = groups.get(of.key) ?? { ...of, people: [] };
      groups.set(of.key, g);
      return g;
    };
    const theirs = new Set(view.people.map((p) => p.person));
    for (const d of days.values()) if (!theirs.has(rowOf(d)) && d.name.toLowerCase().includes(typed)) group(headOf(d));
    for (const p of shown) {
      const of = groupOf(view, p), day = days.get(of.key);
      group(day && of.kind !== "own" ? headOf(day) : of).people.push(p);
    }
    const rank = (p: Person): number => (p.stands_idle ? 0 : this.pins.has(p.person) ? 1 : 2);
    for (const g of groups.values()) g.people.sort((a, b) => rank(a) - rank(b));
    return Array.from(groups.values()).sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));
  }

  private turn(person: string): void {
    if (!this.pins.delete(person)) this.pins.add(person);
    try { this.storage().setItem(KEY, JSON.stringify([...this.pins])); } catch { /* the pin holds while the page is open */ }
    this.say();
  }

  private kept(): string[] {
    try {
      const got: unknown = JSON.parse(this.storage().getItem(KEY) ?? "[]");
      return Array.isArray(got) ? got.filter((x): x is string => typeof x === "string") : [];
    } catch { return []; }
  }
}
