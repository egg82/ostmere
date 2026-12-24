// "Another device": a code to join another device to this game (code.ts), recovery words (words.ts) and the account's browsers
// (browsers.ts). Its parts are made as it opens and taken off the page as it closes, so no code and no words stay in it. They are never
// logged, sent on or stored.
import { openSheet } from "../../../ui/back";
import { el } from "../../../ui/dom";
import type { AccountServer } from "../../shell/account";
import type { ScreenContext } from "../../shell/screen";
import { browsersPart } from "./browsers";
import { codePart } from "./code";
import { wordsPart } from "./words";

export class DeviceSheet {
  private readonly root = el("dialog", "sheet device-sheet");
  private stop: () => void = () => undefined;

  constructor(private readonly account: AccountServer, private readonly word: ScreenContext["word"],
    private readonly reload: () => void = () => location.reload()) {
    this.root.addEventListener("click", (e) => { if (e.target === this.root) this.root.close(); });
    this.root.addEventListener("close", () => { this.stop(); this.root.replaceChildren(); });
  }

  show(): void {
    const code = codePart(this.account, this.word);
    this.stop = code.stop;
    const close = el("button", "quiet-button", this.word("close"));
    close.type = "button";
    close.addEventListener("click", () => this.root.close());
    const actions = el("div", "sheet-actions");
    actions.append(close);
    this.root.setAttribute("aria-label", this.word("heading/devices_heading"));
    this.root.replaceChildren(el("h2", "device-title", this.word("heading/devices_heading")), code.node,
      wordsPart(this.account, this.word), browsersPart(this.account, this.word, this.reload), actions);
    if (!this.root.isConnected) document.body.append(this.root);
    openSheet(this.root);
  }
}
