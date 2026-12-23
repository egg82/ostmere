// What stands at the foot of the screen while a party is picked: how it would end for the party as it is now, what stops it, and Send.
import { el, setText } from "../../ui/dom";
import { MoreCue } from "../../ui/morecue";
import { items } from "../shell/amounts";
import { span } from "../shell/clock";
import { reasons } from "../shell/refusal";
import type { ScreenContext } from "../shell/screen";
import type { Card } from "../work/facts";
import type { Doing } from "../work/doing";
import { oddsRows, outcomesOf } from "./odds";
import type { Party, Pick } from "./pick";

/** The id of the player among the people. */
const PLAYER = "player";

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
    return pick.party !== null && pick.party.blocked === null && pick.ids.length > 0 && pick.ids.length >= card.least && pick.ids.length <= card.most;
  }

  draw(card: Card, pick: Pick, names: readonly string[]): void {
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
    setText(this.note, trouble ? trouble.text : sizeOf(ctx, card, pick) ?? [
      ...(party ? reasons(ctx, party) : []), ...(card.most > 1 && pick.ids.length === card.most ? [ctx.word("party_full")] : [])].join(" "));
    this.note.hidden = this.note.textContent === "";
    setText(this.button, ctx.word(...this.label(pick, names)));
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
    if (under > 0) window.scrollBy(0, under + 8);
  }

  private label(pick: Pick, names: readonly string[]): Parameters<ScreenContext["word"]> {
    if (this.doing.unanswered || pick.trouble?.again) return ["try_again"];
    if (pick.ids.length !== 1) return ["send"];
    return pick.ids[0] === PLAYER ? ["go"] : ["send_one", { person: names[0]! }];
  }
}

function sizeOf(ctx: ScreenContext, card: Card, pick: Pick): string | null {
  const n = pick.ids.length;
  if (n === 0) return ctx.word("nobody_going");
  if (n < card.least) return ctx.word("need_more_people", { n: String(card.least - n) });
  return n > card.most ? `${ctx.word("party_full")}: ${ctx.word("amount", { n: String(n), cap: String(card.most) })}` : null;
}

/** When they would be back, what they take with them, and that the cold makes it longer. */
function tripOf(ctx: ScreenContext, party: Party): string {
  const food = items(party.food_units);
  const takes = [...(party.food_units > 0 ? [`${food} ${ctx.word("many/meals")}`] : []), ...party.fuel.map((f) => `${items(f.units)} ${f.name}`)];
  const parts = [...(party.trip > 0 ? [ctx.word("out_until", { t: span(party.trip) })] : []), ...(takes.length > 0 ? [`${ctx.word("answer_cost")} ${takes.join(", ")}`] : [])];
  return [parts.join(" \u00b7 "), ...(party.cold.length > 0 ? [ctx.word("party_cold")] : [])].filter((t) => t !== "").join(". ");
}
