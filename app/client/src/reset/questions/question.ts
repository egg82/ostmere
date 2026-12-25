// One question on a page of its own: who asks, what, the answers, and a bar at the foot that asks for the confirm before anything is
// paid. An answer that can still be changed is the same page. The reply is the scene that comes in the server's answer.
import type { Wire } from "../../api/reset";
import { el, setText, tapFeedback } from "../../ui/dom";
import { MoreCue } from "../../ui/morecue";
import { noAnswer, whyNot } from "../shell/refusal";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { answersOf, type Answers } from "./answers";
import { isChange, type Asked } from "./asking";
import { prose } from "../talk/leads";
import { costLine, whoAsks } from "./says";

type Answer = Wire["Answer"];

export function questionScreen(ctx: ScreenContext): Screen {
  return new QuestionScreen(ctx);
}

class QuestionScreen implements Screen {
  readonly node = el("main", "question-screen");
  private readonly text = el("div", "question-text");
  /** Says why the last confirm wasn't done. */
  private readonly moved = el("p", "moved");
  private readonly movedCue = new MoreCue(this.moved, this.moved);
  private readonly side = el("div", "question-side");
  private readonly chosen = el("p", "chosen");
  private readonly back = el("button", "quiet-button");
  /** Goes to the answers while they are below the screen. */
  private readonly find = el("button", "quiet-button find");
  private readonly confirm = el("button", "main-button");
  private asked: Asked | null = null;
  private answers: Answers | null = null;
  private picked: Answer | null = null;
  private sending = false;
  /** No answer came to the last confirm: the pick stands, and the button offers to try it again. */
  private unanswered = false;

  constructor(private readonly ctx: ScreenContext) {
    const bar = el("div", "foot-bar");
    this.back.type = this.find.type = this.confirm.type = "button";
    this.moved.setAttribute("role", "status");
    this.chosen.setAttribute("role", "status");
    this.text.tabIndex = -1;
    bar.append(this.moved, this.chosen, this.back, this.find, this.confirm);
    this.node.append(this.text, this.side, bar);
    this.back.addEventListener("click", () => ctx.asking.close());
    this.find.addEventListener("click", () => this.toAnswers());
    this.confirm.addEventListener("click", () => void this.send());
    if (typeof IntersectionObserver !== "undefined") {
      new IntersectionObserver((seen) => { this.find.hidden = seen.at(-1)!.isIntersecting; }, { rootMargin: "0px 0px -120px 0px" }).observe(this.side);
    }
  }

  /** While the answer is on its way the page stays as it is, so nothing moves under the player. */
  holding(): boolean {
    return this.sending;
  }

  draw(view: View): void {
    const asked = this.ctx.asking.asked(view);
    if (!asked || asked === this.asked) return;   // the same view again: what is picked stays
    const was = this.asked, first = was?.question !== asked.question;
    this.asked = asked;
    if (!first && this.named(was, asked, view)) return;
    if (first) {
      setText(this.moved, "");
      if (!isChange(asked)) void this.opened(asked).catch(() => undefined);
    }
    setText(this.back, this.ctx.word("back"));
    setText(this.find, this.ctx.word("answer"));
    this.text.replaceChildren(...(isChange(asked) ? [] : [whoAsks(this.ctx, asked, view, true)]), ...prose(this.ctx, view, asked.paragraphs, isChange(asked) ? [] : asked.links));
    this.text.dataset["question"] = asked.question;
    this.answers = answersOf(this.ctx, { answers: asked.answers, change: isChange(asked), pick: (a) => this.pick(a) });
    this.side.replaceChildren(this.answers.node, ...this.after(asked));
    this.node.classList.toggle("wide", this.answers.node.className === "sides");
    this.pick(null);
    if (first) this.text.focus({ preventScroll: true });
  }

  /** Whoever asks it is met by its being opened, so the view after that is the first to name them. */
  private async opened(q: Wire["Question"]): Promise<void> {
    await this.ctx.actions.look({ question_ids: [q.question] });
    if (q.new) await this.ctx.actions.open();
  }

  /** Whether nothing but who asks is other than it was. Then only that is drawn: the pick stays, and so does the mark till the next time. */
  private named(was: Asked | null, now: Asked, view: View): boolean {
    if (!was || isChange(was) || isChange(now)) return false;
    const like = { ...now, asks: was.asks, new: was.new };
    if (JSON.stringify(like) !== JSON.stringify(was)) return false;
    this.asked = { ...now, new: was.new };
    this.text.querySelector(".asks")?.replaceWith(whoAsks(this.ctx, this.asked, view, true));
    return true;
  }

  /** What follows from answering, and from not answering. */
  private after(q: Asked): HTMLElement[] {
    const out = q.told === null ? [] : [el("p", "told", q.told)];
    if (isChange(q)) out.push(el("p", "leave", this.ctx.word("change_for_now")));
    else if (q.holds !== null) out.push(el("p", "leave", q.holds));
    else if (!q.again) out.push(el("p", "leave", this.ctx.word(q.soon ? "can_leave_soon" : "can_leave")));
    return out;
  }

  private pick(a: Answer | null): void {
    if (this.sending) return;
    if (this.unanswered) setText(this.moved, "");
    this.unanswered = false;
    setText(this.confirm, this.ctx.word("confirm"));
    this.picked = a;
    this.answers?.mark(a?.answer ?? null);
    this.chosen.replaceChildren();
    if (a && this.asked) {
      const cost = costLine(this.ctx, a, isChange(this.asked));
      this.chosen.append(el("b", "", a.button), ...(cost ? [" ", el("span", "", cost)] : []));
    }
    this.chosen.hidden = this.confirm.hidden = a === null;
    this.node.classList.toggle("picked", a !== null);
    if (a) tapFeedback();
  }

  private toAnswers(): void {
    this.side.scrollIntoView({ block: "start" });
    this.side.querySelector<HTMLElement>(".pick")?.focus({ preventScroll: true });
  }

  private async send(): Promise<void> {
    const { asked, picked, ctx } = this;
    if (!asked || !picked || this.sending) return;
    tapFeedback();
    this.sending = true;
    this.unanswered = false;
    setText(this.moved, "");
    this.confirm.setAttribute("aria-busy", "true");
    let refused;
    try {
      refused = await ctx.actions.act({ kind: "answer", question: asked.question, answer: picked.answer });
      if (refused && !refused.view) await ctx.actions.open();   // refused against this very count: what is on screen is old
    } catch {
      this.unanswered = true;
      noAnswer(ctx, this.moved, this.confirm);
      this.movedCue.update();
      return;
    } finally {
      this.sending = false;
      this.confirm.removeAttribute("aria-busy");
    }
    if (!refused) return ctx.asking.close(picked);
    setText(this.moved, whyNot(ctx, refused));
    this.movedCue.update();
    ctx.done();
    this.node.querySelector<HTMLElement>(`[data-answer="${picked.answer}"]`)?.focus({ preventScroll: true });
  }
}
