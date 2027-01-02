// One person on the party board: in the party or not, the odds with them along, or why they can't go.
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";

export interface Seen {
  name: string;
  picked: boolean;
  /** Why they can't go. */
  kept: string | null;
  hurt: boolean;
  /** There is no place for them. */
  full: boolean;
  bar: HTMLElement | null;
  /** What stands under the name. */
  under: HTMLElement[];
}

/** The node and its button are kept from one party to the next, so focus stays where it is. */
export class PersonRow {
  readonly node = el("li", "could-go");
  readonly tap = el("button", "candidate");
  private readonly box = el("span", "person-box");
  private readonly name = el("span", "person-name");
  private readonly under = el("span", "person-under");

  constructor(ctx: ScreenContext, who: Wire["Thing"], view: View, picked: () => void) {
    const words = el("span", "person-words");
    this.tap.type = "button";
    this.tap.dataset["person"] = who.id;
    this.box.setAttribute("aria-hidden", "true");
    words.append(this.name, this.under);
    this.tap.append(this.box, face(ctx.art, who.id, view.people.find((p) => p.person === who.id)?.face ?? null, who.name), words);
    this.tap.addEventListener("click", picked);
    this.node.append(this.tap);
  }

  draw({ name, picked, kept, hurt, full, bar, under }: Seen): void {
    setText(this.name, name);
    this.tap.setAttribute("aria-pressed", String(picked));
    if (!picked && (full || kept !== null)) this.tap.setAttribute("aria-disabled", "true");
    else this.tap.removeAttribute("aria-disabled");
    this.node.classList.toggle("kept", kept !== null);
    this.under.replaceChildren(" ", ...(bar ? [bar, " "] : []), ...(kept === null ? [] : [el("span", hurt ? "why-kept hurt-until" : "why-kept", kept)]), ...under);
  }
}
