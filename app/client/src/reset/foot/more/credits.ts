// Credits (SC79): the line, then each name with its licence, as the server sends them. Asked for as the row is opened.
import type { Wire } from "../../../api/reset";
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Server } from "../../shell/server";

export class CreditsPart {
  readonly node = el("div", "sm-credits");
  private readonly said = el("p", "sm-note");
  private readonly list = el("ul", "sm-names");
  private failed = false;

  constructor(private readonly ask: () => ReturnType<Server["credits"]>, private readonly word: ScreenContext["word"], private readonly changed: () => void) {
    this.said.setAttribute("role", "status");
    this.node.append(this.said, this.list);
  }

  async open(): Promise<void> {
    try {
      const { credits } = await this.ask();
      this.list.replaceChildren(...credits.map(line));
      this.failed = false;
    } catch {
      this.failed = this.list.children.length === 0;
    }
    this.changed();
  }

  /** The line stands over names alone. */
  draw(): void {
    setText(this.said, this.failed ? this.word("no_answer") : this.list.children.length ? this.word("credits_lead") : "");
  }
}

function line({ name, licence }: Wire["Credit"]): HTMLElement {
  const row = el("li", "sm-credit"), who = el("span"), how = el("span");
  setText(who, name);
  setText(how, licence);
  row.append(who, how);
  return row;
}
