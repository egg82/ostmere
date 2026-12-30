// What stands at the foot of the screen while a party is picked: how it would end for the party as it is now, what stops it, and Send.
import { scrollPageBy } from "../frame/scroll";
import { el, setText } from "../../ui/dom";
import { MoreCue } from "../../ui/morecue";
import { itemsNeeded } from "../shell/amounts";
import { lasting, span } from "../shell/clock";
import { reasonOf, reasons } from "../shell/refusal";
import type { ScreenContext, View } from "../shell/screen";
import { amount, type Card } from "../work/facts";
import type { Doing } from "../work/doing";
import { keptNow } from "./hurt";
import { oddsRows, outcomesOf } from "./odds";
import type { Party, Pick } from "./pick";

/** The id of the player among the people. */
const PLAYER = "player";

/** The player alone keeps them, and is out: named now, they leave when the player is home (1130). */
const onceHome = (card: Card, party: Party): boolean =>
  card.job_order !== null && party.cannot_go.length > 0 && party.cannot_go.every((k) => k.person === PLAYER);

export class Foot {
  readonly node = el("div", "party-foot");
  readonly button = el("button", "main-button");
  /** The party's size, what stops it, or that it can't be told. */
  readonly note = el("p", "party-note");
  private readonly odds = el("ul", "outcomes");
  private readonly trip = el("p", "party-trip");
  private readonly cues: MoreCue[];
  /** What was last known of the ways it can end, so that the names stay while the figures are asked for. */
  private last: Party | null = null;
  /** The party as it was when somebody was tapped whom it had no place for. */
  private turned: readonly string[] | null = null;

  constructor(private readonly ctx: ScreenContext, private readonly doing: Doing, tap: () => void) {
    this.button.type = "button";
    this.note.setAttribute("role", "status");
    this.odds.setAttribute("aria-live", "polite");
    this.odds.setAttribute("aria-atomic", "true");
    const words = el("div", "foot-words");
    words.append(this.note, doing.said, this.trip);
    this.node.append(this.odds, words, this.button);
    this.cues = [new MoreCue(this.odds, this.odds), new MoreCue(words, words)];
    this.button.addEventListener("click", tap);
  }

  /** Whether the party can be sent now, or it can be asked about again. */
  ready(card: Card, pick: Pick): boolean {
    if (this.doing.busy) return false;
    if (pick.trouble) return pick.trouble.again;
    return pick.party !== null && (pick.party.blocked === null || onceHome(card, pick.party)) && pick.ids.length > 0 && pick.ids.length >= card.least && pick.ids.length <= card.most;
  }

  /** A tap found no place: that there is no room is said beside whatever else stands, until the party changes. */
  noPlace({ ids }: Pick): void { this.turned = ids; }

  draw(card: Card, view: View, pick: Pick, names: readonly (string | null)[]): void {
    const { ctx } = this;
    const { party, trouble } = pick;
    if (party) this.last = party;
    const all = this.last ? outcomesOf(this.last) : [];
    const known = this.last?.odds?.known !== false;
    if (party || trouble) this.odds.removeAttribute("aria-busy");
    else this.odds.setAttribute("aria-busy", "true");
    this.odds.replaceChildren(...(known ? oddsRows(ctx, all, party?.odds?.chances ?? null) : [el("li", "unknown", ctx.word("odds_unknown"))]));
    this.odds.hidden = this.odds.childElementCount === 0;
    setText(this.trip, party && pick.ids.length > 0 ? tripOf(ctx, party) : "");
    this.trip.hidden = this.trip.textContent === "";
    const stops = trouble ? trouble.text : this.stops(card, view, pick);
    // where nobody on the board can be picked there is nothing to send, and nothing to say of that
    const none = !trouble && pick.ids.length === 0 && this.last !== null && this.last.others.every((o) => o.kept !== null);
    setText(this.note, none ? "" : this.turned === pick.ids && pick.ids.length === card.most ? withFull(stops, ctx.word("party_full")) : stops);
    this.note.hidden = this.note.textContent === "";
    this.button.hidden = none;
    setText(this.button, ctx.word(...this.label(card, pick, names)));
    if (this.doing.busy) this.button.setAttribute("aria-busy", "true");
    else this.button.removeAttribute("aria-busy");
    if (this.ready(card, pick)) this.button.removeAttribute("aria-disabled");
    else this.button.setAttribute("aria-disabled", "true");
    for (const cue of this.cues) cue.update();
  }

  /** What was just said makes the foot taller, and near the top of its card a taller foot reaches below the screen. The browser
   * takes a stuck foot's button for one in view, so the page is moved by what is short. */
  keepOnScreen(): void {
    const floor = window.innerHeight - parseFloat(getComputedStyle(this.node).bottom);
    const under = this.button.getBoundingClientRect().bottom - floor;
    if (under > 0) scrollPageBy(under + 8);
  }

  /** What the server says stops these goes before the count: it may be about somebody the page doesn't know of. */
  private stops(card: Card, view: View, { ids, party }: Pick): string {
    const { ctx } = this;
    const n = ids.length;
    if (n === 0) return ctx.word("nobody_going");
    if (n > card.most) return `${ctx.word("party_full")}: ${ctx.word("amount", { n: String(n), cap: String(card.most) })}`;
    // between two goes of a card that goes by itself, the days are all that stops it (EN89)
    if (card.goes_at !== null && party?.blocked?.waits_for.join() === "days" && party.cannot_go.length === 0 && n >= card.least) return ctx.word("goes_in", { t: span(card.goes_at - ctx.now()) });
    // the rows above say it by name of each one, so what is written for all of them stands here once
    const why = party?.blocked ? reasonOf(ctx, party.blocked) : null;
    const said = party ? reasons(ctx, { ...party, cannot_go: keptNow(ctx, view, party).filter((k) => k.because === null || k.because !== why) }) : [];
    if (said.length === 0 && n < card.least) return ctx.word("need_more_people", { n: String(card.least - n) });
    if (said.length > 0) return said.join(" ");
    // only where nothing else stands (SC27), which isn't known while the party is asked about
    return party && card.most > 1 && n === card.most && this.doing.said.textContent === "" ? ctx.word("party_full") : "";
  }

  private label(card: Card, pick: Pick, names: readonly (string | null)[]): Parameters<ScreenContext["word"]> {
    if (this.doing.unanswered || pick.trouble?.again) return ["try_again"];
    if (card.job_order !== null) return ["when_ready"];
    if (pick.ids.length !== 1) return ["send"];
    if (pick.ids[0] === PLAYER) return ["go"];
    return names[0] ? ["send_one", { person: names[0] }] : ["send"];   // no answer has named them yet
  }
}

function withFull(stops: string, full: string): string {
  if (stops === "" || stops === full) return full;
  return `${/[.!?]$/.test(stops) ? stops : `${stops}.`} ${full}`;
}

/** When they would be back, what they take with them, and that the cold makes it longer. */
function tripOf(ctx: ScreenContext, party: Party): string {
  const food = itemsNeeded(party.food_units);
  const takes = [...(party.food_units > 0 ? [`${food} ${ctx.word(food === "1" ? "meals" : "many/meals")}`] : []), ...party.fuel.map(amount)];
  const parts = [...(party.trip > 0 ? [ctx.word("out_until", { t: lasting(party.trip) })] : []), ...(takes.length > 0 ? [takes.join(", ")] : [])];
  return [parts.join(" \u00b7 "), ...(party.cold.length > 0 ? [ctx.word("party_cold")] : [])].filter((t) => t !== "").join(". ");
}
