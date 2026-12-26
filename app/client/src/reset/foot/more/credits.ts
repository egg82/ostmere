// Credits (SC79): whose art it is, with the words of that line that the sheets make a link, and the stains. Then the line and each name, with its
// licence if it has one, as the server sends them: asked for as the row is opened.
import type { Wire } from "../../../api/reset";
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Server } from "../../shell/server";

export class CreditsPart {
  readonly node = el("div", "sm-credits");
  private readonly before = el("span");
  private readonly artist = el("a");
  private readonly after = el("span");
  private readonly stains = el("p", "sm-note");
  private readonly said = el("p", "sm-note");
  private readonly list = el("ul", "sm-names");
  private failed = false;

  constructor(private readonly ask: () => ReturnType<Server["credits"]>, private readonly word: ScreenContext["word"], private readonly changed: () => void) {
    const art = el("p", "sm-note");
    Object.assign(this.artist, { target: "_blank", rel: "noopener" });
    art.append(this.before, this.artist, this.after);
    this.said.setAttribute("role", "status");
    this.node.append(art, this.stains, this.said, this.list);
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
    const name = this.word("link_words/credits_art"), [before = "", after = ""] = this.word("credits_art").split(name);
    this.artist.href = this.word("link/credits_art");
    setText(this.artist, name);
    setText(this.before, before);
    setText(this.after, after);
    setText(this.stains, this.word("credits_stains"));
    setText(this.said, this.failed ? this.word("no_answer") : this.list.children.length ? this.word("credits_lead") : "");
  }
}

function line({ name, licence }: Wire["Credit"]): HTMLElement {
  const row = el("li", "sm-credit"), who = el("span");
  setText(who, name);
  row.append(who);
  if (licence !== null) {
    const how = el("span");
    setText(how, licence);
    row.append(how);
  }
  return row;
}
