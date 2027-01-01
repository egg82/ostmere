// One question on a page of its own: who asks, what, the answers, and a bar at the foot that asks for the confirm before anything is
// paid. An answer that can still be changed is the same page. The reply is the scene that comes in the server's answer.
import type { Wire } from "../../api/reset";
import { el, setText, tapFeedback } from "../../ui/dom";
import { MoreCue } from "../../ui/morecue";
import { noAnswer, whyNot } from "../shell/refusal";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { answersOf, type Answers } from "./answers";
import { isChange, type Asked } from "./asking";
import { ledTo, prose } from "../talk/leads";
import { caseOf, costLine, since, whoAsks } from "./says";
import { closes, opens } from "../sound/press";

type Answer = Wire["Answer"];

export function questionScreen(ctx: ScreenContext): Screen {
  return new QuestionScreen(ctx);
}

/** All that the text and the answers say and lead to, but for who asks, whether it is new, and what an answer costs and lacks. */
function shapeOf(q: Asked, view: View): string {
  return JSON.stringify([ledTo(view, isChange(q) ? [] : q.links),
    { ...q, asks: null, asked_days: null, new: null, answers: q.answers.map((a) => ({ ...a, cost: null, blocked: null, starts: null })) }]);
}

function askersOf(q: Asked, view: View): string {
  if (isChange(q)) return "";
  const names = q.asks.map((who) => ({ to: "person" as const, id: who.id, words: who.name }));
  return JSON.stringify([q.new, ledTo(view, names), q.asks.map((who) => view.people.find((p) => p.person === who.id)?.face)]);
}

/** What a pick is kept against: the answers there are, and whether the picked one can be and what it costs. */
function sawOf(q: Asked, a: Answer): string {
  return JSON.stringify([q.answers.filter((x) => caseOf(x) !== "hidden").map((x) => [x.answer, x.button]),
    caseOf(a), a.cost.map((c) => [c.store, c.need_units]), a.work_name, a.cost_work,
    a.starts && [a.starts.stages_left, a.starts.cost.map((c) => [c.store, c.need_units])]]);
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
  /** What the page on screen says, but for what moves by itself, and who asks. */
  private standing = "";
  private who = "";

  constructor(private readonly ctx: ScreenContext) {
    const bar = el("div", "foot-bar");
    this.back.type = this.find.type = this.confirm.type = "button";
    this.moved.setAttribute("role", "status");
    this.chosen.setAttribute("role", "status");
    this.text.tabIndex = -1;
    opens(this.find);
    closes(this.back);
    bar.append(this.moved, this.chosen, this.back, this.find, this.confirm);
    this.node.append(this.text, this.side, bar);
    this.back.addEventListener("click", () => ctx.asking.close());
    this.find.addEventListener("click", () => this.toAnswers());
    this.confirm.addEventListener("click", () => void this.send());
    if (typeof IntersectionObserver !== "undefined") {
      new IntersectionObserver((seen) => { this.find.hidden = seen.at(-1)!.isIntersecting; }, { rootMargin: "0px 0px -120px 0px" }).observe(this.side);
    }
  }

  /** While the answer is on its way the page stays, with the one that was given as chosen: what follows from it only the server knows. */
  holding(): boolean {
    return this.sending;
  }

  draw(view: View): void {
    const asked = this.ctx.asking.asked(view);
    if (!asked || asked === this.asked) return;   // the same view again: what is picked stays
    const was = this.asked, first = was?.question !== asked.question;
    if (!first && this.kept(asked, view)) return;
    this.asked = asked;
    this.standing = shapeOf(asked, view);
    if (first) {
      setText(this.moved, "");
      if (!isChange(asked)) void this.opened(asked).catch(() => undefined);
    }
    setText(this.back, this.ctx.word("back"));
    setText(this.find, this.ctx.word("answer"));
    this.who = askersOf(asked, view);
    this.text.replaceChildren(...(isChange(asked) ? [] : [whoAsks(this.ctx, asked, view, true)]), ...prose(this.ctx, view, asked.paragraphs, isChange(asked) ? [] : asked.links));
    this.text.dataset["question"] = asked.question;
    this.answers = answersOf(this.ctx, { answers: asked.answers, view, change: isChange(asked), pick: (a) => { this.pick(a); tapFeedback(); } });
    this.side.replaceChildren(this.answers.node, ...this.after(asked));
    this.node.classList.toggle("wide", this.answers.node.className === "sides");
    this.pick(this.recalled(asked));
    if (first) this.text.focus({ preventScroll: true });
  }

  /** The one on screen, drawn again with its buttons kept: what is picked stays, and so does the mark of a new one till the next time.
   * False: it says something else now, and is made anew. */
  private kept(now: Asked, view: View): boolean {
    if (!this.asked || !this.answers || shapeOf(now, view) !== this.standing || !this.answers.update(now.answers, view)) return false;
    this.asked = isChange(now) || isChange(this.asked) ? now : { ...now, new: this.asked.new };
    if (!isChange(this.asked)) this.askers(this.asked, view);
    this.answers.mark(this.picked?.answer ?? null);
    const picked = now.answers.find((a) => a.answer === this.picked?.answer);
    if (picked) this.choose(picked);
    return true;
  }

  /** Who asks and since when. The names are to tap, so the line is made anew only when they are other than they were. */
  private askers(q: Wire["Question"], view: View): void {
    const who = askersOf(q, view), line = this.text.querySelector<HTMLElement>(".asks")!;
    if (who !== this.who) line.replaceWith(whoAsks(this.ctx, q, view, true));
    else setText(line.querySelector(".since-when")!, since(q.asked_days));
    this.who = who;
  }

  /** Whoever asks it is met by its being opened, so the view after that is the first to name them. */
  private async opened(q: Wire["Question"]): Promise<void> {
    await this.ctx.actions.look({ question_ids: [q.question] });
    if (q.new) await this.ctx.actions.open();
  }

  /** What follows from answering, and from not answering. */
  private after(q: Asked): HTMLElement[] {
    const out = q.told === null ? [] : [el("p", "told", q.told)];
    if (isChange(q)) return out;
    if (q.holds !== null) out.push(el("p", "leave", q.holds));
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
    if (a && this.asked) this.choose(a);
    this.chosen.hidden = this.confirm.hidden = a === null;
    this.node.classList.toggle("picked", a !== null);
  }

  /** The pick that was left here, while it is still what the player saw. */
  private recalled(q: Asked): Answer | null {
    const kept = this.ctx.asking.picks.get(q.question);
    const a = q.answers.find((x) => x.answer === kept?.answer);
    return a && sawOf(q, a) === kept?.saw ? a : null;
  }

  /** What is picked, and what it takes, as the bar below says it. */
  private choose(a: Answer): void {
    this.picked = a;
    this.ctx.asking.picks.set(this.asked!.question, { answer: a.answer, saw: sawOf(this.asked!, a) });
    const cost = costLine(this.ctx, a);
    this.chosen.replaceChildren(el("b", "", a.button), ...(cost ? [" ", el("span", "", cost)] : []));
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
    this.answers?.given(picked.answer);
    const hand = document.activeElement === this.confirm;
    this.node.classList.add("sent");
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
      this.answers?.given(null);
      this.node.classList.remove("sent");
      if (hand) this.confirm.focus({ preventScroll: true });
    }
    ctx.asking.picks.delete(asked.question);   // answered, or refused: then it is to be picked again
    if (!refused) return ctx.asking.close(picked);
    this.standing = "";   // refused: the page is made anew from how things stand, and the pick is to be made again
    setText(this.moved, whyNot(ctx, refused));
    this.movedCue.update();
    ctx.done();
    this.node.querySelector<HTMLElement>(`[data-answer="${picked.answer}"]`)?.focus({ preventScroll: true });
  }
}
