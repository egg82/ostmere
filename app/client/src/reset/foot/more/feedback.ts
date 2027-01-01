// Feedback: a box, the line saying what travels with the words, and Send. The line turns to thanks, or to saying that the words
// didn't go. One for the page, so that what was typed and not sent is there whatever has been up since: only a send clears it.
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Server } from "../../shell/server";
import { button } from "./row";

/** The server's limit on a text (ashfall_app/feedback/routes.py, TEXT_MAX). */
const MAX = 2000;

export class FeedbackPart {
  readonly node = el("div", "sm-feedback");
  readonly field = el("textarea", "feedback-field");
  private readonly note = el("p", "sm-note");
  private readonly send = button("main-button", () => void this.submit());
  private sending = false;
  private said: "feedback_thanks" | "feedback_later" | null = null;

  constructor(private readonly post: Server["feedback"], private readonly word: ScreenContext["word"], private readonly changed: () => void) {
    this.field.maxLength = MAX;
    this.field.rows = 4;
    this.field.addEventListener("input", () => { this.said = null; this.draw(); this.changed(); });
    this.note.setAttribute("role", "status");
    const line = el("div", "sm-send");
    line.append(this.note, this.send);
    this.node.append(this.field, line);
  }

  get draft(): boolean {
    return this.field.value.trim() !== "";
  }

  draw(): void {
    this.field.placeholder = this.word("feedback_prompt");
    this.field.setAttribute("aria-label", this.word("feedback_prompt"));
    setText(this.note, this.word(this.said ?? "feedback_note"));
    this.note.classList.toggle("bad", this.said === "feedback_later");
    setText(this.send, this.word("feedback_send"));
    this.send.disabled = this.sending || !this.draft;
  }

  private async submit(): Promise<void> {
    const typed = this.field.value, words = typed.trim();
    if (this.sending || words === "") return;
    this.sending = true;
    this.said = null;
    this.draw();
    const kept = await this.post(words).then(() => true, () => false);
    this.sending = false;
    // only what was sent: what has been typed after it since stays
    if (kept && this.field.value.startsWith(typed)) this.field.value = this.field.value.slice(typed.length).trimStart();
    this.said = kept ? "feedback_thanks" : "feedback_later";
    this.draw();
    this.changed();
  }
}
