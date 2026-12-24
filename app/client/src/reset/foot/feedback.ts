// The Feedback sheet: a box, a line saying what travels with the words, Send and Not now. A send that reaches the server thanks the
// player and closes the sheet; one that does not says so and keeps the words. Not now keeps them too: only a send clears them.
// One for the page, so that the draft is there whatever screen has been up since.
import { openSheet } from "../../ui/back";
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Server } from "../shell/server";

/** The server's limit on a text (ashfall_app/feedback/routes.py, TEXT_MAX). */
const MAX = 2000;
const THANKS_MS = 1500;

export class FeedbackSheet {
  private readonly root = el("dialog", "sheet");
  private readonly field = el("textarea", "feedback-field");
  private readonly note = el("p", "feedback-note");
  private readonly result = el("p", "feedback-result");
  private readonly cancel = el("button", "quiet-button");
  private readonly send = el("button", "main-button");
  private sending = false;
  private closing: number | undefined;

  constructor(private readonly post: Server["feedback"], private readonly word: ScreenContext["word"]) {
    this.field.maxLength = MAX;
    this.field.rows = 6;
    this.field.addEventListener("input", () => this.sync());
    this.result.setAttribute("role", "status");
    this.cancel.type = this.send.type = "button";
    this.cancel.addEventListener("click", () => this.root.close());
    this.send.addEventListener("click", () => void this.submit());
    const actions = el("div", "sheet-actions");
    actions.append(this.cancel, this.send);
    this.root.append(this.field, this.note, this.result, actions);
    this.root.addEventListener("click", (e) => { if (e.target === this.root) this.root.close(); });
  }

  show(): void {
    window.clearTimeout(this.closing);
    this.root.setAttribute("aria-label", this.word("feedback_open"));
    this.field.placeholder = this.word("feedback_prompt");
    this.field.setAttribute("aria-label", this.word("feedback_prompt"));
    this.note.textContent = this.word("feedback_note");
    this.cancel.textContent = this.word("feedback_cancel");
    this.send.textContent = this.word("feedback_send");
    this.result.textContent = "";
    this.sync();
    if (!this.root.isConnected) document.body.append(this.root);
    openSheet(this.root);
  }

  private sync(): void {
    this.send.disabled = this.sending || this.field.value.trim() === "";
  }

  private async submit(): Promise<void> {
    const words = this.field.value.trim();
    if (this.sending || words === "") return;
    this.sending = true;
    this.result.textContent = "";
    this.sync();
    const kept = await this.post(words).then(() => true, () => false);
    this.sending = false;
    if (kept) this.field.value = "";
    this.result.textContent = this.word(kept ? "feedback_thanks" : "feedback_later");
    this.sync();
    if (kept) this.closing = window.setTimeout(() => this.root.close(), THANKS_MS);
  }
}
