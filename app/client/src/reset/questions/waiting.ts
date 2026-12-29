// "Waiting on you": every open question, oldest first, with who asks, since when and what waits on it (SC16, SC19).
import type { Wire } from "../../api/reset";
import { el, only, rekey, setText, tapFeedback } from "../../ui/dom";
import { fill } from "../places/townsrow";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { givenKey, givenNode } from "./given";
import { whoAsks } from "./says";
import { closes, opens } from "../sound/press";

export interface QuestionRow { node: HTMLButtonElement; draw(q: Wire["Question"], view: View): void }

/** One question as a row to tap, here and on the home screen. The row is kept while the question stands; what it says moves. */
export function questionRow(ctx: ScreenContext, question: string): QuestionRow {
  const node = el("button", "question-row");
  node.type = "button";
  node.dataset.question = question;
  opens(node);
  node.addEventListener("click", () => { tapFeedback(); ctx.asking.open(question); });
  return {
    node,
    draw: (q, view) => {
      const asks = whoAsks(ctx, q, view);
      fill(node, [asks.textContent, q.new, q.asks.map((who) => view.people.find((p) => p.person === who.id)?.face), q.paragraphs[0], q.holds],
        () => [asks, el("span", "row-text", q.paragraphs[0]), ...(q.holds === null ? [] : [el("span", "row-holds", q.holds)])]);
    },
  };
}

/** The list alone, for the Book's page. */
export function waitingList(ctx: ScreenContext): Screen {
  const node = el("div", "waiting-list");
  const none = el("p");
  let rows = new Map<string, QuestionRow>();
  return {
    node,
    draw: (view) => {
      rows = rekey(view.questions, (q) => q.question, rows, (q) => questionRow(ctx, q.question));
      for (const q of view.questions) rows.get(q.question)!.draw(q, view);
      setText(none, ctx.word("waiting_empty"));
      only(node, view.questions.length ? Array.from(rows.values(), (r) => r.node) : [none]);
    },
  };
}

export function waitingScreen(ctx: ScreenContext): Screen {
  const node = el("main", "waiting-screen");
  const name = el("h1", "screen-title");
  const list = waitingList(ctx);
  const bar = el("div", "foot-bar");
  const back = el("button", "quiet-button");
  back.type = "button";
  closes(back);
  back.addEventListener("click", () => ctx.asking.closeList());
  name.tabIndex = -1;
  bar.append(back);
  const given = el("div");
  node.append(name, given, list.node, bar);
  return {
    node,
    draw: (view) => {
      setText(name, ctx.word("heading/waiting"));
      setText(back, ctx.word("back"));
      fill(given, givenKey(ctx), () => givenNode(ctx));
      list.draw(view);
      if (!node.contains(document.activeElement)) name.focus({ preventScroll: true });
    },
  };
}
