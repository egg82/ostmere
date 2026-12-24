// A transfer code, large, with its QR code and how long it still works; once that is up it is gone, and a new one can be made.
import type { TransferCode } from "../../../api/types";
import { el, setText } from "../../../ui/dom";
import { qrSvg } from "../../../ui/devices/qr";
import { refusedWord, type AccountServer } from "../../shell/account";
import { ticking } from "../../shell/clock";
import type { ScreenContext } from "../../shell/screen";

/** `stop` is for the sheet closing: no countdown runs unseen, and an answer still on its way is dropped. */
export function codePart(account: AccountServer, word: ScreenContext["word"]): { node: HTMLElement; stop(): void } {
  const node = el("section", "device-part device-code");
  const code = el("p", "device-code-text");
  const tile = el("div", "qr-tile");
  const note = el("p", "device-note");
  const again = el("button", "quiet-button", word("code_new"));
  again.type = "button";
  node.append(el("p", "device-lead", word("code_lead")), code, tile, note, again);
  let timer: number | undefined, stopped = false;

  const gone = (why: string): void => {
    window.clearInterval(timer);
    setText(code, "");
    tile.replaceChildren();
    tile.hidden = true;
    setText(note, why);
    again.hidden = false;
  };

  const show = (made: TransferCode): void => {
    const endsAt = performance.now() + made.expires_in_s * 1000;
    const tick = (): void => {
      const left = (endsAt - performance.now()) / 1000;
      if (left > 0) setText(note, word("code_note", { d: ticking(left) }));
      else gone(word("code_gone"));
    };
    setText(code, made.transfer_code);
    tile.replaceChildren(qrSvg(made.qr, made.transfer_code));
    tile.hidden = false;
    timer = window.setInterval(tick, 1000);
    tick();
  };

  const make = async (): Promise<void> => {
    gone("");
    again.hidden = true;
    try {
      const made = await account.makeCode();
      if (!stopped) show(made);
    } catch (e) {
      gone(word(refusedWord(e)));
    }
  };

  again.addEventListener("click", () => void make());
  void make();
  return { node, stop: () => { stopped = true; window.clearInterval(timer); } };
}
