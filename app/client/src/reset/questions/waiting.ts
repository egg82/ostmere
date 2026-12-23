// "Waiting on you": every open question, oldest first, with who asks, since when and what waits on it (SC16, SC19).
import type { Wire } from "../../api/reset";
import { el, setText, tapFeedback } from "../../ui/dom";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { givenNode } from "./given";
import { whoAsks } from "./says";

/** One question as a row to tap, here and on the home screen. */
export function questionRow(ctx: ScreenContext, q: Wire["Question"], view: View): HTMLButtonElement {
  const node = el("button", "question-row");
  node.type = "button";
  node.dataset.question = q.question;
  node.append(whoAsks(ctx, q, view), el("span", "row-text", q.paragraphs[0]));
  if (q.holds !== null) node.append(el("span", "row-holds", q.holds));
  node.addEventListener("click", () => { tapFeedback(); ctx.asking.open(q.question); });
  return node;
}

/** The list alone, for the Book's page. */
export function waitingList(ctx: ScreenContext): Screen {
  const node = el("div", "waiting-list");
  return {
    node,
    draw: (view) => node.replaceChildren(...(view.questions.length
      ? view.questions.flatMap((q) => [questionRow(ctx, q, view), ...ctx.notes.beside(ctx, view, "question", q.question)]) : [el("p", "", ctx.word("waiting_empty"))])),
  };
}

export function waitingScreen(ctx: ScreenContext): Screen {
  const node = el("main", "waiting-screen");
  const name = el("h1", "screen-title");
  const list = waitingList(ctx);
  const bar = el("div", "foot-bar");
  const back = el("button", "quiet-button");
  back.type = "button";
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
      given.replaceChildren(...givenNode(ctx));
      list.draw(view);
      name.focus({ preventScroll: true });
    },
  };
}
