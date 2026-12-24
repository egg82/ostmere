// Everybody the player has met, on the town's page (SC72): who is in town, the pinned first and then by crew, and anybody at all by
// searching their name. A pin is kept in this browser; the wire has no place for one.
import { el, setText } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { Still } from "../work/still";
import { personRow } from "./person";

type Person = View["people"][number];

const KEY = "ostmere.reset.pins";

export class Townsfolk {
  readonly node = el("div", "townsfolk");
  private readonly search = el("input", "people-search");
  private readonly list = el("div");
  private readonly pins: Set<string>;
  private view: View | null = null;
  private readonly still: Still;

  /** `storage` is asked for on each use: even naming `localStorage` can throw. */
  constructor(private readonly ctx: ScreenContext, private readonly town: string,
    private readonly storage: () => Storage = () => localStorage) {
    this.still = new Still(ctx.press, () => this.say());
    this.pins = new Set(this.kept());
    this.search.type = "search";
    this.search.addEventListener("input", () => this.say());
    this.node.append(this.search, this.list);
  }

  draw(view: View): void {
    this.view = view;
    const label = this.ctx.word("heading/people");
    this.search.setAttribute("aria-label", label);
    this.search.setAttribute("placeholder", label);
    this.say();
  }

  private say(): void {
    const { view, ctx } = this;
    if (!view) return;
    const typed = this.search.value.trim().toLowerCase();
    const shown = view.people.filter((p) => (typed === "" ? p.at_place?.id === this.town || this.pins.has(p.person)
      : p.name.toLowerCase().includes(typed)));
    const does = this.still.say(new Map(shown.map((p) => [p.person, p.doing ?? ""])));
    const groups = new Map<string, { name: string | null; people: Person[] }>([["pinned", { name: null, people: [] }], ["", { name: null, people: [] }]]);
    for (const p of shown) {
      const key = this.pins.has(p.person) ? "pinned" : p.in_crew?.id ?? "";
      let group = groups.get(key);
      if (!group) groups.set(key, group = { name: p.in_crew!.name, people: [] });
      group.people.push(p);
    }
    const focused = (document.activeElement as HTMLElement | null)?.dataset?.["pin"];
    this.list.replaceChildren(...[...groups.values()].filter((g) => g.people.length > 0).flatMap((g) => {
      const list = el("ul", "place-people");
      list.append(...g.people.map((p) => this.row(view, { ...p, doing: does.get(p.person) || null })));
      return g.name === null ? [list] : [el("h3", "crew-name", g.name), list];
    }));
    if (shown.length === 0) this.list.replaceChildren(el("p", "nobody", ctx.word("nobody_here")));
    if (focused !== undefined) this.list.querySelector<HTMLElement>(`[data-pin="${focused}"]`)?.focus();
  }

  private row(view: View, p: Person): HTMLElement {
    const row = personRow(this.ctx, view, p);
    const on = this.pins.has(p.person);
    const pin = el("button", "pin", on ? "★" : "☆");
    pin.type = "button";
    pin.dataset["pin"] = p.person;
    pin.setAttribute("aria-label", p.name);
    pin.setAttribute("aria-pressed", String(on));
    pin.addEventListener("click", () => this.turn(p.person));
    row.querySelector(".person-said")!.after(pin);
    return row;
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
