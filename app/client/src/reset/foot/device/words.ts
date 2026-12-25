// Recovery words: made on a press (where there are some already, on a second press of another button, and the first one says Keep
// by then, so a double tap makes nothing) and shown once. Whether there are some is asked first: the button isn't there until then.
import type { RecoveryWords } from "../../../api/types";
import { wordsFields } from "../../../ui/devices/wordsform";
import { el, setText } from "../../../ui/dom";
import { notMadeWord, refusedWord, type AccountServer } from "./account";
import type { ScreenContext } from "../../shell/screen";
import { button } from "../more/row";

export function wordsPart(account: AccountServer, word: ScreenContext["word"]): HTMLElement {
  const node = el("section", "sm-words device-words");
  const line = el("div", "sm-item"), what = el("p"), under = el("small", "", word("words_why")), acts = el("div", "sm-acts");
  const shown = el("div", "device-shown");
  const note = el("p", "sm-note device-note");
  note.setAttribute("role", "status");
  let had = false, asked = false, busy = false;

  const draw = (): void => {
    setText(under, word(asked ? "words_replace_costs" : "words_why"));
    setText(own, word(asked ? "ask_keep" : had ? "words_replace" : "words_make_short"));
    go.hidden = !asked;
    go.disabled = own.disabled = busy;
  };

  const show = ({ words, label }: RecoveryWords): void => {
    line.remove();
    const said = { note: word("words_once"), save: word("words_save"), copy: word("words_copy"), copied: word("words_copied"), copyFailed: word("words_copy_failed") };
    const form = wordsFields(said, words, label, note, { action: location.pathname, save: "main-button", copy: "quiet-button", row: "sm-acts", note: "sm-note" });
    node.prepend(el("p", "sm-lab", word("heading/words_heading")));
    shown.replaceChildren(form.form);
    form.save.focus();
  };

  const make = async (): Promise<void> => {
    busy = true;
    draw();
    setText(note, "");
    try {
      show(await account.makeWords());
    } catch (e) {
      setText(note, word(notMadeWord(e)));
    }
    busy = false;
    draw();
  };

  const go = button("main-button", () => void make());
  go.textContent = word("words_replace");
  const own = button("quiet-button", () => {
    if (!had) return void make();
    asked = !asked;
    draw();
  });
  own.hidden = go.hidden = true;
  what.append(el("span", "", word("heading/words_heading")), under);
  acts.append(go, own);
  line.append(what, acts);
  node.append(line, shown, note);

  void account.me().then((me) => {
    had = me.account?.has_words ?? false;
    own.hidden = false;
    draw();
  }, (e: unknown) => { setText(note, word(refusedWord(e))); });
  return node;
}
