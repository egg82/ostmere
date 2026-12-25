// The people on the town's page (SC72): who is in town and whose day the player sets wherever they are, the pinned first and then by
// crew, and anybody at all by searching their name. A row is a tap from its day, and so is a crew's name (SC1). A pin is kept in
// this browser; the wire has no place for one.
import { el, rekey, place, setText } from "../../ui/dom";
import { dayName } from "../mixes/entry";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { Still } from "../work/press";
import { dayButton, fill, TownsRow, type Day, type Person } from "./townsrow";

const KEY = "ostmere.reset.pins";

interface Group { readonly key: string; readonly name: string | null; readonly people: Person[] }

/** The days of others that the player sets: each is that person's or crew's page. */
export const daysToSet = (view: View): Day[] => (partOpen(view, "mix") ? view.days.slice(1) : []);

class Crew {
  readonly node = el("section", "crew");
  private readonly head = el("h3", "crew-name");
  private button: HTMLButtonElement | null = null;
  readonly list = el("ul", "place-people");

  draw(ctx: ScreenContext, name: string | null, day: Day | undefined, open: (owner: string) => void): void {
    this.head.hidden = name === null && !day;
    if (day) {
      this.button ??= dayButton(day.owner, open);
      fill(this.button, [dayName(ctx, day)], () => [dayName(ctx, day)]);
      if (this.button.parentNode !== this.head) this.head.replaceChildren(this.button);
    } else setText(this.head, name ?? "");
    place(this.node, [this.head, this.list]);
  }
}

export class Townsfolk {
  readonly node = el("div", "townsfolk");
  private readonly search = el("input", "people-search");
  private readonly list = el("div");
  private readonly nobody = el("p", "nobody");
  private readonly pins: Set<string>;
  private rows = new Map<string, TownsRow>();
  private crews = new Map<string, Crew>();
  private view: View | null = null;
  private readonly still: Still;
  private readonly food: Still;

  /** `toDay` opens the mix editor on somebody's day, where the page stands somewhere that can show it. `storage` is asked for on each
   *  use: even naming `localStorage` can throw. */
  constructor(private readonly ctx: ScreenContext, private readonly town: string, private readonly toDay?: (owner: string) => void,
    private readonly storage: () => Storage = () => localStorage) {
    this.still = new Still(ctx.press, () => this.say());
    this.food = new Still(ctx.press, () => this.say());
    this.pins = new Set(this.kept());
    this.search.type = "search";
    this.search.addEventListener("input", () => this.say());
    this.node.append(this.search, this.list, this.nobody);
  }

  draw(view: View): void {
    this.view = view;
    const label = this.ctx.word("heading/people");
    this.search.setAttribute("aria-label", label);
    this.search.setAttribute("placeholder", label);
    this.search.hidden = view.people.length < 2;
    this.say();
  }

  /** The days the player sets here, by whose they are. */
  private days(view: View): Map<string, Day> {
    return new Map((this.toDay ? daysToSet(view) : []).map((d) => [d.owner, d]));
  }

  private say(): void {
    const { view } = this;
    if (!view) return;
    const days = this.days(view), typed = this.search.value.trim().toLowerCase();
    const shown = view.people.filter((p) => (typed === "" ? p.at_place?.id === this.town || this.pins.has(p.person) || days.has(p.person)
      : p.name.toLowerCase().includes(typed)));
    const groups = this.groups(shown, Array.from(days.values()).filter((d) => !view.people.some((p) => p.person === d.owner) && d.name.toLowerCase().includes(typed)));
    const open = (owner: string): void => { this.toDay?.(owner); };
    const doing = this.still.say(new Map(shown.map((p) => [p.person, p.doing ?? ""])));
    const food = this.food.say(new Map(Array.from(days.values(), (d) => [d.owner, d.doing ?? ""])));
    this.crews = rekey(groups, (g) => g.key, this.crews, () => new Crew());
    this.rows = rekey(shown, (p) => p.person, this.rows, (p) => new TownsRow(this.ctx, p.person, () => { this.turn(p.person); }));
    for (const g of groups) {
      const crew = this.crews.get(g.key)!;
      crew.draw(this.ctx, g.name, days.get(g.key), open);
      place(crew.list, g.people.map((p) => this.rows.get(p.person)!.node));
      for (const p of g.people) {
        this.rows.get(p.person)!.draw(view, p, { doing: doing.get(p.person) ?? "", food: food.get(p.person) ?? "",
          away: p.at_place?.id !== this.town, pinned: view.people.length < 2 ? null : this.pins.has(p.person) }, days.get(p.person), open);
      }
    }
    place(this.list, groups.map((g) => this.crews.get(g.key)!.node));
    setText(this.nobody, this.ctx.word("nobody_here"));
    this.nobody.hidden = groups.length > 0;
  }

  /** The pinned, those in no crew, then each crew. `headed`: the days that are no row's here, a crew's as a rule, each under its own name. */
  private groups(shown: readonly Person[], headed: readonly Day[]): Group[] {
    const groups = new Map<string, Group>(["pinned", ""].map((key) => [key, { key, name: null, people: [] }]));
    const group = (key: string, name: string | null): Group => {
      const g = groups.get(key) ?? { key, name, people: [] };
      groups.set(key, g);
      return g;
    };
    for (const p of shown) (this.pins.has(p.person) ? group("pinned", null) : group(p.in_crew?.id ?? "", p.in_crew?.name ?? null)).people.push(p);
    for (const d of headed) group(d.owner, d.name);
    return Array.from(groups.values()).filter((g) => g.people.length > 0 || g.name !== null);
  }

  private turn(person: string): void {
    if (!this.pins.delete(person)) this.pins.add(person);
    try { this.storage().setItem(KEY, JSON.stringify([...this.pins])); } catch { /* the pin holds while the page is open */ }
    this.say();
    this.list.querySelector<HTMLElement>(`[data-pin="${person}"]`)?.focus();
  }

  private kept(): string[] {
    try {
      const got: unknown = JSON.parse(this.storage().getItem(KEY) ?? "[]");
      return Array.isArray(got) ? got.filter((x): x is string => typeof x === "string") : [];
    } catch { return []; }
  }
}
