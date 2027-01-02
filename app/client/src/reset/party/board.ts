// The party board on an open card (SC27 to SC29): everybody who could go, the odds for the party as it is picked, and beside each other
// name the odds with that person along. It opens with the usual party picked, so sending them is one tap.
import { scrollPageBy } from "../frame/scroll";
import type { Wire } from "../../api/reset";
import { el, pulse, setText, tapFeedback } from "../../ui/dom";
import { inside } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import type { Card } from "../work/facts";
import type { Drawn, Part } from "../work/parts";
import { walkersBar } from "./bars";
import { Foot } from "./foot";
import { hurtOf } from "./hurt";
import { oddsWith, outcomesOf } from "./odds";
import { PersonRow } from "./person";
import { Pick, type Party } from "./pick";
import { sounds } from "../sound/press";

const LIST = new Intl.ListFormat("en");

export const boardPart = (ctx: ScreenContext): Part => new Board(ctx);

const sameOnes = (a: readonly string[], b: readonly string[]): boolean => a.length === b.length && a.every((x) => b.includes(x));

/** Everybody who goes: the names, those going along last, and how many go beside them. */
function whoGoes(ctx: ScreenContext, { going, along, unnamed }: Wire["Party"]): string {
  const names = [...going.map(inside), ...along];
  if (unnamed === 0) return LIST.format(names);
  const n = String(unnamed);
  if (names.length === 0) return ctx.word(unnamed === 1 ? "only_others_one" : "only_others", { n });
  return ctx.word(unnamed === 1 ? "and_others_one" : "and_others", { people: names.join(", "), n });
}

class Board implements Part {
  readonly node = el("section", "party-board");
  private readonly title = el("h4", "part-title");
  private readonly size = el("p", "party-size");
  private readonly empty = el("p", "party-empty");
  private readonly list = el("ul", "could-go-list");
  private readonly doing: Doing;
  private readonly foot: Foot;
  private readonly pick: Pick;
  private readonly rows = new Map<string, PersonRow>();
  /** Everybody who could go, where they were first put, so nobody moves under the player's finger. */
  private people: Wire["Thing"][] = [];
  /** What was last said, for the reasons that stand while the next party is asked about. */
  private last: Party | null = null;
  private card: Card | null = null;
  private view: View | null = null;
  /** The player has changed the party, so a new view leaves it as it is. */
  private theirs = false;

  constructor(private readonly ctx: ScreenContext) {
    this.doing = new Doing(ctx, () => this.show());
    this.foot = new Foot(ctx, this.doing, () => { void this.send(); });
    this.pick = new Pick(ctx, () => this.show());
    this.list.addEventListener("focusin", (e) => { window.setTimeout(() => this.clear(e.target as HTMLElement), 0); });
    this.node.append(this.title, this.size, this.empty, this.list, this.foot.node);
  }

  get said(): HTMLElement { return this.doing.said; }

  draw({ card, view }: Drawn): void {
    const fresh = this.view !== view;
    this.card = card;
    this.view = view;
    this.doing.draw();
    this.node.hidden = card.most === 0 || card.out.length > 0 || card.back_at !== null || card.job_order === "stands";
    if (this.node.hidden) { this.theirs = false; this.last = null; return; }
    if (fresh) this.lookAgain(card);
  }

  /** The party the player has picked, or else the usual one, as things stand now. */
  private lookAgain(card: Card): void {
    const ids = this.theirs ? this.pick.ids : card.usual;
    if (card.if_empty && sameOnes(card.if_empty.going.map((t) => t.id), ids)) this.pick.have(card.if_empty);
    else void this.pick.ask(card.card, ids);
  }

  private show(): void {
    const { ctx, card, pick } = this;
    if (!card || this.node.hidden) return;
    if (pick.party) this.know(pick.party);
    const { last } = this;
    if (last) this.doing.retell((person) => hurtOf(ctx, last, person));
    setText(this.title, ctx.word("heading/who_can_go"));
    setText(this.size, ctx.word("least_most", { n: String(card.least), m: String(card.most) }));
    const empty = card.unfilled ? ctx.word(card.unfilled) : card.if_empty ? ctx.word("if_nobody", { people: whoGoes(ctx, card.if_empty) })
      : card.goes_at !== null ? ctx.word("goes_in", { t: span(card.goes_at - ctx.now()) })   // it goes by itself, and only the days are sure
      : ctx.word("waits_sent");
    // the rule's line stands until somebody is tapped: the pick is then the player's, and the rule binds only itself (EN44)
    setText(this.empty, empty);
    this.empty.hidden = this.theirs && card.unfilled !== null;
    for (const t of this.people) this.row(t, card);
    sounds(this.foot.button, card.press);
    this.foot.draw(card, this.view!, pick, pick.ids.map((id) => this.people.find((t) => t.id === id)?.name ?? null));
  }

  /** Those who go first, then those who could, then those who can't. Whoever is there already stays put. */
  private know(party: Party): void {
    if (this.last === null) { this.people = []; this.rows.clear(); this.list.replaceChildren(); }
    this.last = party;
    const others = [...party.others.filter((o) => o.kept === null), ...party.others.filter((o) => o.kept !== null)].map((o) => ({ id: o.person, name: o.name }));
    const now = [...party.going, ...others];
    for (const gone of this.people.filter((t) => !now.some((n) => n.id === t.id))) { this.rows.get(gone.id)!.node.remove(); this.rows.delete(gone.id); }
    this.people = [...this.people.filter((t) => now.some((n) => n.id === t.id)), ...now.filter((n) => !this.people.some((t) => t.id === n.id))];
    for (const t of this.people.filter((p) => !this.rows.has(p.id))) {
      const row = new PersonRow(this.ctx, t, this.view!, () => this.tapped(t.id));
      this.rows.set(t.id, row);
      this.list.append(row.node);
    }
  }

  private row(t: Wire["Thing"], card: Card): void {
    const { party, ids } = this.pick;
    const picked = ids.includes(t.id);
    const other = this.last?.others.find((o) => o.person === t.id);
    const hurt = this.last && hurtOf(this.ctx, this.last, t.id);
    const now = party?.others.find((o) => o.person === t.id);
    const under = party && !picked && now?.odds?.known ? oddsWith(this.ctx, outcomesOf(party), party.odds?.chances ?? null, now.odds.chances) : [];
    const bar = this.last?.bars?.find((b) => b.person === t.id);   // a server of the image before this one sends none
    this.rows.get(t.id)!.draw({
      name: t.name, picked, full: card.most > 1 && ids.length >= card.most, under,
      kept: hurt ?? other?.kept ?? this.last?.cannot_go.find((k) => k.person === t.id)?.because ?? null, hurt: hurt !== null, bar: bar ? walkersBar(this.ctx, bar) : null,
    });
  }

  /** By keyboard the browser scrolls to whoever has focus, but doesn't know that the foot is over the list. */
  private clear(at: HTMLElement): void {
    const under = at.getBoundingClientRect().bottom - this.foot.node.getBoundingClientRect().top;
    if (under <= 0 || !at.matches(":focus-visible")) return;
    const sheet = at.closest(".card-sheet");   // a sheet scrolls itself
    if (sheet) sheet.scrollTop += under + 8;
    else scrollPageBy(under + 8);
  }

  private tapped(id: string): void {
    const { card, pick, doing } = this;
    if (!card || doing.busy) return;
    const { tap } = this.rows.get(id)!;
    sounds(tap, null);
    const picked = pick.ids.includes(id);
    if (!picked && this.last?.others.find((o) => o.person === id)?.kept) return;
    if (!picked && card.most > 1 && pick.ids.length >= card.most) {
      sounds(tap, "refused");
      this.foot.noPlace(pick);
      this.show();
      return pulse(this.foot.note, "here");
    }
    tapFeedback();
    this.theirs = true;
    doing.forget();
    void pick.ask(card.card, picked ? pick.ids.filter((x) => x !== id) : card.most === 1 ? [id] : [...pick.ids, id]);
  }

  private async send(): Promise<void> {
    const { card, pick, foot, doing } = this;
    if (!card || doing.busy) return;
    if (!foot.ready(card, pick)) return pulse(foot.note, "here");
    tapFeedback();
    if (pick.trouble) return void pick.ask(card.card, pick.ids);
    const got = await doing.ask({ kind: "send", card: card.card, person_ids: [...pick.ids] });
    if (got === "done") {
      this.theirs = false;
      if (!this.node.hidden && this.card) this.lookAgain(this.card);
    }
    else {
      if (got && !got.view) await this.ctx.actions.open();   // refused against this very count: what is on screen is old
      foot.keepOnScreen();
    }
  }
}
