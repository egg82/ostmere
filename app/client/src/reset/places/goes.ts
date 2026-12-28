// Under somebody's day: why they can't be moved, and their pin (SC72). Where they can be is in the list of mixes (mixes/list/places.ts).
import { el, setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Person } from "./townsrow";

export class Places {
  /** Whose day this is. */
  person: string | null = null;
  readonly stays = el("p", "person-stays");
  readonly pin = el("button", "quiet-button person-pin");

  constructor(private readonly ctx: ScreenContext, turn: (person: string) => void) {
    this.pin.type = "button";
    this.pin.addEventListener("click", () => { turn(this.person!); });
  }

  /** `pinned` is null where a pin is no use. */
  draw(p: Person, pinned: boolean | null): void {
    setText(this.stays, p.stays ?? "");
    this.stays.hidden = p.can_go.length > 0 || p.stays === null;
    setText(this.pin, this.ctx.word(pinned ? "unpin" : "pin"));
    this.pin.hidden = pinned === null;
  }
}
