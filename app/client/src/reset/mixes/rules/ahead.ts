// The days' rules as the player sees them while a change is on its way (SC75): drawn as it is made, sent one request at a time with the
// newest list waiting, and back to the server's when a change isn't taken.
import type { Wire } from "../../../api/reset";
import type { Action, Actions } from "../../shell/actions";
import type { Doing } from "../../work/doing";
import type { View } from "../../shell/screen";
import type { PartyRule } from "./order";
import { setRules, type Rule } from "./ruleset";

/** What the player has made of one day, and what of it is still to send. */
interface Want { rules?: Rule[]; mix?: string; unsent: Set<"rules" | "mix"> }
type Save = Extract<Action, { kind: "save_mix" }>;

export class Ahead {
  private readonly wanted = new Map<string, Want>();
  private sending = false;
  /** The rule for jobs with one place as the player has made it, and whether it is still to send. */
  private order: { rule: PartyRule; unsent: boolean } | null = null;
  /** The mixes that a rule asked for: those still to send, which go before any rule, and those the view doesn't have yet. */
  private readonly saves: Save[] = [];
  private readonly made = new Map<string, Save>();
  /** The list last sent for each day, as it was sent. */
  private readonly last = new Map<string, string>();

  /** `rested` is told once all is sent and taken. */
  constructor(private readonly actions: Actions, private readonly doing: Doing, private readonly redraw: () => void,
    private readonly rested: () => void) {}

  rules(owner: string, rules: Rule[]): void { this.want(owner, "rules").rules = rules; this.go(); }
  mix(owner: string, mix: string): void { this.want(owner, "mix").mix = mix; this.go(); }

  party(rule: PartyRule): void { this.order = { rule, unsent: true }; this.go(); }

  /** A mix for a rule that is asked for next. Where it isn't taken, neither is the rule. */
  make(save: Save): void {
    this.saves.push(save);
    this.made.set(save.mix, save);
  }

  /** The server's view with what is on its way: the mixes, and the rule for jobs with one place. */
  view(theirs: View): View {
    for (const m of theirs.mixes) this.made.delete(m.mix);
    if (this.order && !this.sending && !this.order.unsent && !this.actions.untold) this.order = null;
    if (this.order) theirs = { ...theirs, party_order: this.order.rule };
    if (this.made.size === 0) return theirs;
    const coming = [...this.made.values()].map((s) => ({ mix: s.mix, name: s.name!, parts: s.parts as View["mixes"][number]["parts"], retired: null }));
    return { ...theirs, mixes: [...theirs.mixes, ...coming] };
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
    return { ...theirs, rules: want.rules ?? theirs.rules, active: want.mix ?? theirs.active };
  }

  private want(owner: string, what: "rules" | "mix"): Want {
    const want = this.wanted.get(owner) ?? { unsent: new Set() };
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
    const save = this.saves.shift();
    if (save) return save;
    if (this.order?.unsent) {
      this.order.unsent = false;
      return { kind: "set_party_rule", ...this.order.rule };
    }
    for (const [owner, want] of this.wanted) {
      for (const what of want.unsent) {
        want.unsent.delete(what);
        if (what === "mix") return { kind: "run_mix", owner, mix: want.mix! };
        const action = setRules(owner, want.rules!), sign = JSON.stringify(action);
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
      this.made.clear();
      this.saves.length = 0;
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
  const on = theirs.rule_on === null ? -1 : at(theirs.rule_on);
  return { ...day, rule_on: on < 0 ? null : on, passed: all(theirs.passed), jobs_over: all(theirs.jobs_over), holding: all(theirs.holding), background_on: all(theirs.background_on), and_waits: all(theirs.and_waits) };
}
