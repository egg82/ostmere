// The party picked on one card, and what the server says of it. An answer to a party that has been changed since is dropped.
import type { Wire } from "../../api/reset";
import { reasons } from "../shell/refusal";
import type { ScreenContext } from "../shell/screen";

export type Party = Wire["Party"];

export class Pick {
  ids: readonly string[] = [];
  /** What is said of these very people. Null while it is asked, and when it can't be told. */
  party: Party | null = null;
  /** Why nothing is said of them, once that is known. */
  trouble: { text: string; again: boolean } | null = null;
  private turn = 0;

  constructor(private readonly ctx: ScreenContext, private readonly changed: () => void) {}

  /** The view said it already. */
  have(party: Party): void {
    this.turn += 1;
    this.ids = party.going.map((t) => t.id);
    this.party = party;
    this.trouble = null;
    this.changed();
  }

  async ask(card: string, ids: readonly string[]): Promise<void> {
    const mine = this.turn += 1;
    this.ids = ids;
    this.party = null;
    this.trouble = null;
    this.changed();
    let got: Awaited<ReturnType<ScreenContext["actions"]["party"]>>;
    try {
      got = await this.ctx.actions.party(card, [...ids]);
      if (got === null && mine === this.turn) got = await this.ctx.actions.open();   // still catching up: the view that comes asks again
    } catch {
      if (mine === this.turn) this.fail({ text: this.ctx.word("no_answer"), again: true });
      return;
    }
    if (mine !== this.turn || got === null) return;   // changed, or a new view asked again
    if ("why" in got) this.fail({ text: reasons(this.ctx, got).join(" ") || this.ctx.word("cant_now"), again: false });
    else { this.party = got; this.changed(); }
  }

  private fail(trouble: Pick["trouble"]): void {
    this.trouble = trouble;
    this.changed();
  }
}
