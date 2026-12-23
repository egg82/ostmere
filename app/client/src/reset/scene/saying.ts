// The lines said so far, oldest first, in a box that scrolls. A screen reader hears each as it is added, once: a line is put in
// whole and its words are never touched again.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { face } from "./face";
import { sameVoice } from "./play";

type Line = Wire["Line"];

export class Saying {
  readonly node = el("div", "saying");
  private last: Line | undefined;

  constructor(private readonly ctx: ScreenContext) {
    this.node.setAttribute("role", "log");
    this.node.setAttribute("aria-live", "polite");
    this.node.setAttribute("aria-relevant", "additions");
    this.node.tabIndex = 0;   // so the keys can scroll it
  }

  clear(): void {
    this.node.replaceChildren();
    this.last = undefined;
  }

  /** Adds these and brings the first of them into view: the last when they all fit. */
  add(lines: readonly Line[]): void {
    for (const old of Array.from(this.node.children)) old.classList.add("old");
    const made = lines.map((l) => {
      const node = lineNode(this.ctx, l, sameVoice(l, this.last));
      this.last = l;
      return node;
    });
    this.put(made);
  }

  /** What went in the stores and what came out, after the last line. */
  moved(amounts: readonly { text: string; out: boolean }[]): void {
    if (amounts.length === 0) return;
    const list = el("ul", "moved");
    list.append(...amounts.map((a) => el("li", a.out ? "out" : "in", a.text)));
    const more = this.moreBelow();   // lines still to be read: they stay where they are
    this.node.append(list);
    if (!more) this.node.scrollTop = this.node.scrollHeight;
  }

  /** Scrolls on by most of a boxful if there is more below. False: the end is in view. */
  pageOn(): boolean {
    const { node } = this;
    if (!this.moreBelow()) return false;
    node.scrollTop += node.clientHeight * 0.8;
    return true;
  }

  private moreBelow(): boolean {
    return this.node.scrollHeight - this.node.scrollTop - this.node.clientHeight > 4;
  }

  private put(nodes: HTMLElement[]): void {
    this.node.append(...nodes);
    const first = nodes[0];
    if (first) this.node.scrollTop = first.offsetTop - 8;   // the browser stops at the end of the scroll
  }

}

/** One line, with who says it over it unless the line before was theirs too. */
export function lineNode(ctx: ScreenContext, line: Line, same: boolean): HTMLElement {
  const node = el("div", `said ${line.voice}`);
  node.dataset.line = line.line;
  if (!same) node.append(whoSays(ctx, line));
  else node.classList.add("same");
  const words = el("p", "words");
  if (line.struck) {
    const drawn = el("s", "", line.text);
    drawn.setAttribute("aria-hidden", "true");
    words.append(drawn, el("span", "heard-only", ctx.word("struck", { text: line.text })));
  } else words.textContent = line.text;
  node.append(words);
  return node;
}

function whoSays(ctx: ScreenContext, line: Line): HTMLElement {
  if (line.voice === "telling") return el("p", "who heard-only", ctx.word("telling"));
  if (line.voice === "journal") return el("p", "who", ctx.word("journal"));
  const name = line.name ?? "";
  const who = el("p", "who");
  who.append(face(ctx.art, line.person ?? "", line.face, name), el("span", "name", name));
  return who;
}
