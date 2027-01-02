// The days' rules as the player sees them while a change is on its way (SC75): drawn as it is made, sent one request at a time with the
// newest list waiting, and back to the server's when a change isn't taken.
import type { Wire } from "../../../api/reset";
import type { Action, Actions } from "../../shell/actions";
import type { Doing } from "../../work/doing";
import type { View } from "../../shell/screen";
import type { PartyRule } from "./order";
import { setRules, type Rule } from "./ruleset";

/** What the player has made of one day, and what of it is still to send. */
interface Want { list?: { rules: Rule[]; under: number | null }; mix?: string; unsent: Set<"rules" | "mix">; /** Next's row was moved, by now or before: a list says where it stands. */ placed: boolean }

export class Ahead {
  private readonly wanted = new Map<string, Want>();
  private sending = false;
  /** The rule for jobs with one place as the player has made it, and whether it is still to send. */
  private order: { rule: PartyRule; unsent: boolean } | null = null;
  /** The list last sent for each day, as it was sent. */
  private readonly last = new Map<string, string>();

  /** `rested` is told once all is sent and taken. */
  constructor(private readonly actions: Actions, private readonly doing: Doing, private readonly redraw: () => void,
    private readonly rested: () => void) {}

  /** `under`: how many of them stand under Next. Null: the day has no such row. */
  rules(owner: string, rules: Rule[], under: number | null): void {
    const want = this.want(owner, "rules");
    want.list = { rules, under };
    want.placed ||= !!under;
    this.go();
  }
  mix(owner: string, mix: string): void { this.want(owner, "mix").mix = mix; this.go(); }

  party(rule: PartyRule): void { this.order = { rule, unsent: true }; this.go(); }

  /** The server's view with the rule for jobs with one place that is on its way. */
  view(theirs: View): View {
    if (this.order && !this.sending && !this.order.unsent && !this.actions.untold) this.order = null;
    return this.order ? { ...theirs, party_order: this.order.rule } : theirs;
  }

  /** The server's day with what the player has done since. */
  day(theirs: Wire["Day"]): Wire["Day"] {
    const want = this.wanted.get(theirs.owner);
    if (!want) return theirs;
    if (!this.sending && want.unsent.size === 0 && !this.actions.untold) {
      this.wanted.delete(theirs.owner);
      this.last.delete(theirs.owner);
      return theirs;
    }
    want.placed ||= !!theirs.under_next;
    return { ...theirs, rules: want.list?.rules ?? theirs.rules, under_next: want.list ? want.list.under : theirs.under_next, active: want.mix ?? theirs.active };
  }

  private want(owner: string, what: "rules" | "mix"): Want {
    const want = this.wanted.get(owner) ?? { unsent: new Set(), placed: false };
    this.wanted.set(owner, want);
    want.unsent.add(what);
    return want;
  }

  private go(): void {
    this.redraw();
    if (!this.sending) void this.send();
  }

  /** The next thing to send, or null when nothing is left. */
  private next(): Action | null {
    if (this.order?.unsent) {
      this.order.unsent = false;
      return { kind: "set_party_rule", ...this.order.rule };
    }
    for (const [owner, want] of this.wanted) {
      for (const what of want.unsent) {
        want.unsent.delete(what);
        if (what === "mix") return { kind: "run_mix", owner, mix: want.mix! };
        const action = setRules(owner, want.list!.rules, want.placed ? want.list!.under : null), sign = JSON.stringify(action);
        // moved and moved back while one was out: the server has it already
        if (sign === this.last.get(owner)) continue;
        this.last.set(owner, sign);
        return action;
      }
    }
    return null;
  }

  private async send(): Promise<void> {
    this.sending = true;
    let taken = false;
    for (let action = this.next(); action; action = this.next()) {
      // what the last answer left, which the page may not have been told yet, is what this was made on
      taken = await this.doing.ask(action, this.actions.untold) === "done";
      if (taken) continue;
      this.wanted.clear();
      this.last.clear();
      this.order = null;
      break;
    }
    this.sending = false;
    this.redraw();
    if (taken) this.rested();
  }
}

/** The server's marks on a list that isn't the server's yet: each goes with its rule. `now` and `was` are the two lists' ids by place. */
export function marksOn(day: Wire["Day"], theirs: Wire["Day"], now: readonly number[], was: readonly number[]): Wire["Day"] {
  const at = (n: number): number => now.indexOf(was[n]!);
  const all = (places: readonly number[]): number[] => places.map(at).filter((n) => n >= 0);
  const over = theirs.rules_over.map((o) => ({ ...o, rule: at(o.rule) })).filter((o) => o.rule >= 0);
  const on = theirs.rule_on === null ? -1 : at(theirs.rule_on);
  return { ...day, rule_on: on < 0 ? null : on, passed: all(theirs.passed), rules_over: over, holding: all(theirs.holding), background_on: all(theirs.background_on), and_waits: all(theirs.and_waits) };
}
