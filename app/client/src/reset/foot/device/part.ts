// "Another device": a code to join another device to this game (code.ts), recovery words (words.ts) and the account's browsers
// (browsers.ts). Its parts are made as it opens and taken off the page as it closes, so no code and no words stay in it. They are never
// logged, sent on or stored.
import { el } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { AccountServer } from "./account";
import { browsersPart } from "./browsers";
import { codePart } from "./code";
import { wordsPart } from "./words";

export function devicePart(account: AccountServer, word: ScreenContext["word"], reload: () => void = () => location.reload()) {
  const node = el("div", "sm-device");
  let stop: () => void = () => undefined;
  return {
    node,
    open(): void {
      const code = codePart(account, word);
      stop = code.stop;
      node.replaceChildren(code.node, wordsPart(account, word), browsersPart(account, word, reload));
    },
    close(): void {
      stop();
      node.replaceChildren();
    },
  };
}
