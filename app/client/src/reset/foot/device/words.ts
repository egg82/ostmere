// Recovery words: made on a tap (where there are some already, on a second tap that says the old ones stop working) and shown once.
// Whether there are some is asked first: the button isn't there until that is known.
import type { RecoveryWords } from "../../../api/types";
import { wordsFields } from "../../../ui/devices/wordsform";
import { el, setText } from "../../../ui/dom";
import { notMadeWord, refusedWord, type AccountServer } from "./account";
import type { ScreenContext } from "../../shell/screen";

export function wordsPart(account: AccountServer, word: ScreenContext["word"]): HTMLElement {
  const node = el("section", "device-part device-words");
  const shown = el("div", "device-shown");
  const ask = el("p", "device-note", word("words_replace_ask"));
  const make = el("button", "quiet-button");
  const note = el("p", "device-note");
  note.setAttribute("role", "status");
  make.type = "button";
  make.hidden = ask.hidden = true;
  node.append(el("h3", "device-heading", word("heading/words_heading")), el("p", "device-lead", word("words_lead")), shown, ask, make, note);
  let had = false;

  const show = ({ words, label }: RecoveryWords): void => {
    ask.hidden = make.hidden = true;
    const said = { note: word("words_note"), save: word("words_save"), copy: word("words_copy"), copied: word("words_copied"), copyFailed: word("words_copy_failed") };
    const form = wordsFields(said, words, label, note, { action: location.pathname, save: "main-button", copy: "quiet-button", row: "device-acts", note: "device-note" });
    shown.replaceChildren(form.form);
    form.save.focus();
  };

  make.addEventListener("click", async () => {
    if (had && ask.hidden) {
      ask.hidden = false;
      return;
    }
    make.disabled = true;
    setText(note, "");
    try {
      show(await account.makeWords());
    } catch (e) {
      setText(note, word(notMadeWord(e)));
    }
    make.disabled = false;
  });

  void account.me().then((me) => {
    had = me.account?.has_words ?? false;
    setText(make, word(had ? "words_remake" : "words_make"));
    make.hidden = false;
  }, (e: unknown) => { setText(note, word(refusedWord(e))); });
  return node;
}
