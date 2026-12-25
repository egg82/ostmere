// A transfer code, large, with its QR code and how long it still works; once that is up it is gone, and a new one can be made.
import type { TransferCode } from "../../../api/types";
import { el, setText } from "../../../ui/dom";
import { qrSvg } from "../../../ui/devices/qr";
import { notMadeWord, type AccountServer } from "./account";
import { ticking } from "../../shell/clock";
import type { ScreenContext } from "../../shell/screen";
import { button } from "../more/row";

/** `stop` is for the part closing: no countdown runs unseen, and an answer still on its way is dropped. */
export function codePart(account: AccountServer, word: ScreenContext["word"]): { node: HTMLElement; stop(): void } {
  const node = el("section", "sm-code device-code");
  const code = el("p", "device-code-text");
  const tile = el("div", "qr-tile");
  const note = el("p", "sm-note device-note");
  const how = el("p", "sm-note", word("code_how")), once = el("p", "sm-note", word("code_once")), side = el("div");
  const again = button("quiet-button", () => void make());
  again.textContent = word("code_new");
  side.append(how, code, once, note, again);
  node.append(tile, side);
  let timer: number | undefined, stopped = false;

  const gone = (why: string): void => {
    window.clearInterval(timer);
    setText(code, "");
    tile.replaceChildren();
    tile.hidden = how.hidden = once.hidden = true;
    node.classList.toggle("gone", why !== "");
    setText(note, why);
    again.hidden = false;
  };

  const show = (made: TransferCode): void => {
    const endsAt = performance.now() + made.expires_in_s * 1000;
    const tick = (): void => {
      const left = (endsAt - performance.now()) / 1000;
      if (left > 0) setText(note, word("code_left", { d: ticking(left) }));
      else gone(word("code_gone"));
    };
    setText(code, made.transfer_code);
    node.classList.remove("gone");
    tile.replaceChildren(qrSvg(made.qr, made.transfer_code));
    tile.hidden = how.hidden = once.hidden = false;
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
      gone(word(notMadeWord(e)));
    }
  };

  void make();
  return { node, stop: () => { stopped = true; window.clearInterval(timer); } };
}
