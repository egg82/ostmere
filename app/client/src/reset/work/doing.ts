// One thing at a time that the player asks for at a card: it is on its way, it was refused and why, or no answer came to it.
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import type { Action } from "../shell/actions";
import type { Meant } from "../shell/turn/meant";
import { whyNot } from "../shell/refusal";
import type { ScreenContext, View } from "../shell/screen";

export class Doing {
  /** Why the last one wasn't done. */
  readonly said = el("p", "refused");
  busy = false;
  private view: View | null = null;
  /** The refusal that `said` is telling. */
  private refused: Wire["Refused"] | null = null;
  /** The view on screen when no answer came; the next view says how things stand. */
  private lost: View | null = null;

  /** `changed` is called when what is above may have changed; `told` is why, where the button above says it. */
  constructor(private readonly ctx: ScreenContext, private readonly changed: () => void, private readonly told: () => readonly string[] = () => []) {
    this.said.setAttribute("role", "status");
  }

  /** No answer came, so the button for it offers to try again. */
  get unanswered(): boolean { return this.lost !== null; }

  /** Whether it was done, or why it was refused. Null: no answer came, or another is on its way. */
  async ask(action: Action, meant?: Meant): Promise<"done" | Wire["Refused"] | null> {
    if (this.busy) return null;
    this.busy = true;
    this.lost = null;
    this.refused = null;
    this.said.textContent = "";
    this.changed();
    try {
      const got = await this.ctx.actions.act(action, meant);
      this.refused = got;
      if (got) this.said.textContent = whyNot(this.ctx, got, this.told());
      return got ?? "done";
    } catch {
      this.lost = this.view;
      this.said.textContent = this.ctx.word("no_answer");
      return null;
    } finally {
      this.busy = false;
      this.changed();
    }
  }

  /** Tells the refusal again, with what has since been learnt of why somebody is kept. */
  retell(kept: (person: string) => string | null): void {
    const got = this.refused;
    if (got) setText(this.said, whyNot(this.ctx, { ...got, cannot_go: got.cannot_go.map((k) => ({ ...k, because: kept(k.person) ?? k.because })) }));
  }

  /** The player is on to something else. */
  forget(): void {
    this.lost = null;
    this.refused = null;
    this.said.textContent = "";
  }

  draw(view: View): void {
    this.view = view;
    if (this.lost && this.lost !== view) this.forget();
  }
}
