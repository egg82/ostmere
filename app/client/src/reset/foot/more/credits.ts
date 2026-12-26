// Credits (SC79): whose art it is, with the artist's name a link to their site, and the stains. Then the line and each name, with its
// licence if it has one, as the server sends them: asked for as the row is opened.
import type { Wire } from "../../../api/reset";
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Server } from "../../shell/server";

/** The name as `credits_art` writes it: the sheets mark no words of a line as a link. */
const ARTIST = { name: "Jason Perry", url: "https://finalbossblues.com" };

export class CreditsPart {
  readonly node = el("div", "sm-credits");
  private readonly before = el("span");
  private readonly after = el("span");
  private readonly stains = el("p", "sm-note");
  private readonly said = el("p", "sm-note");
  private readonly list = el("ul", "sm-names");
  private failed = false;

  constructor(private readonly ask: () => ReturnType<Server["credits"]>, private readonly word: ScreenContext["word"], private readonly changed: () => void) {
    const art = el("p", "sm-note"), artist = el("a");
    Object.assign(artist, { href: ARTIST.url, target: "_blank", rel: "noopener", textContent: ARTIST.name });
    art.append(this.before, artist, this.after);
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
    const [before = "", after = ""] = this.word("credits_art").split(ARTIST.name);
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
