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
  /** There is no place for them. */
  full: boolean;
  /** What stands under the name. */
  under: HTMLElement[];
}

/** The node and its button are kept from one party to the next, so focus stays where it is. */
export class PersonRow {
  readonly node = el("li", "could-go");
  private readonly tap = el("button", "person");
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
    // by keyboard: clear of the foot, which the browser doesn't know is over the list
    this.tap.addEventListener("focus", () => { if (this.tap.matches(":focus-visible")) this.tap.scrollIntoView({ block: "nearest" }); });
    this.node.append(this.tap);
  }

  draw({ name, picked, kept, full, under }: Seen): void {
    setText(this.name, name);
    this.tap.setAttribute("aria-pressed", String(picked));
    if (!picked && (full || kept !== null)) this.tap.setAttribute("aria-disabled", "true");
    else this.tap.removeAttribute("aria-disabled");
    this.node.classList.toggle("kept", kept !== null);
    this.under.replaceChildren(" ", ...(kept === null ? [] : [el("span", "why-kept", kept)]), ...under);
  }
}
