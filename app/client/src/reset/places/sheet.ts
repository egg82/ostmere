// The sheet of somebody on the town's page (SC72): all that their row has, their day, and the places they can be. A press on a
// place moves them at once and the sheet stays, with Undo.
import { el, only, setText } from "../../ui/dom";
import { dayName } from "../mixes/entry";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { face } from "../scene/face";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { openOver } from "../work/onesheet";
import { Places, type ToDay } from "./goes";
import { atWork, dayButton, factsOf, fill, fillDay, saidOf, type Day, type Person } from "./townsrow";

export class PersonSheet {
  private readonly node = el("dialog", "sheet person-sheet");
  private readonly head = el("div", "person-head");
  private readonly facts = el("div", "person-facts");
  private readonly answers = el("div", "person-answers");
  private readonly day = el("div", "person-day");
  private readonly close = el("button", "quiet-button");
  private readonly work: ReturnType<typeof atWork>;
  private readonly places: Places;
  private decided = new Map<string, Decided>();
  private dayTap: HTMLButtonElement | null = null;
  private toDay: ToDay | undefined;
  /** What the sheet opened over. */
  private over: HTMLElement | null = null;
  /** Whose sheet is up. */
  get person(): string | null { return this.places.person; }

  constructor(private readonly ctx: ScreenContext, turn: (person: string) => void, private readonly redraw: () => void) {
    this.work = atWork(ctx);
    this.places = new Places(ctx, redraw, turn, () => { this.node.close(); }, (person, back) => { this.open(person, this.over!, back); });
    this.close.type = "button";
    this.close.addEventListener("click", () => { this.node.close(); });
    const actions = el("div", "sheet-actions");
    actions.append(this.places.pin, this.close);
    this.node.append(this.head, this.facts, this.answers, this.day, this.places.list, this.places.stays, this.places.said, this.places.undo, actions);
    this.node.addEventListener("click", (e) => { if (e.target === this.node) this.node.close(); });
    // a name tapped in the sheet leads to a page the sheet would cover
    this.node.addEventListener("click", (e) => { if ((e.target as Element).closest(".way")) this.node.close(); }, true);
    this.node.addEventListener("close", () => { this.places.forget(); });
  }

  /** `tile` is on the page that it opens over. Drawn before it is up, so that the keyboard finds something in it to stand on. */
  open(person: string, tile: HTMLElement, back: Action | null = null): void {
    this.places.show(person, back);
    this.over = tile;
    this.redraw();
    openOver(tile, this.node);
  }

  /** `day`: theirs, where the player can set it. `pinned` is null where a pin is no use. */
  draw(view: View, p: Person, says: { doing: string; away: boolean; pinned: boolean | null }, day: Day | undefined, toDay: ToDay | undefined): void {
    const { ctx } = this;
    this.toDay = toDay;
    const facts = factsOf(ctx, view, p, says.away);
    fill(this.head, [p.person, p.face, p.name, p.stands_idle], () => [face(ctx.art, p.person, p.face, p.name, p.stands_idle), el("h3", "sheet-name", p.name)]);
    const doing = !facts.idle && says.doing;
    fill(this.facts, [...facts.shape, doing], () => [saidOf(doing ? el("span", "person-doing", doing) : null, p, facts, this.work.node)]);
    this.work.draw(view, p.card);
    this.decided = decidedRows(ctx, changeableOn(view, { person: p.person }), this.decided);
    only(this.answers, Array.from(this.decided.values(), (r) => r.node));
    this.answers.hidden = this.answers.childElementCount === 0;
    this.day.hidden = !day;
    if (day) this.drawDay(view, day);
    this.places.draw(view, p, day, toDay, says.pinned);
    setText(this.close, ctx.word("close"));
  }

  private drawDay(view: View, day: Day): void {
    this.dayTap ??= dayButton(day.owner, (owner) => { this.node.close(); this.toDay?.(owner); });
    this.dayTap.dataset["owner"] = day.owner;
    const name = dayName(this.ctx, day);
    fillDay(this.ctx, view, this.dayTap, day, [name], () => {
      const said = el("span", "person-said", name);
      said.setAttribute("aria-hidden", "true");   // the button's own words for who can't see end with it
      return [said];
    });
    if (this.dayTap.parentNode !== this.day) this.day.replaceChildren(this.dayTap);
  }
}
