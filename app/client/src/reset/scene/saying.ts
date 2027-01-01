// The lines said so far, oldest first, in a box that scrolls, each scene's in a part of its own. A screen reader hears each as it is added, once: a line is put in
// whole and its words are never touched again.
import type { Wire } from "../../api/reset";
import { el, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { WordId } from "../shell/words";
import { leads, linked } from "../talk/leads";
import { face } from "./face";
import type { Gain } from "../shell/amounts";
import { sameVoice, type Said } from "./play";
import { opens } from "../sound/press";

type Line = Wire["Line"];

/** What the links in the lines lead from, and what is done with where one leads. */
export interface Following { view: View; went(go: () => void): void }

export class Saying {
  readonly node = el("div", "saying");
  private last: Line | undefined;
  /** The lines of the scene that is on. */
  private part = el("div", "scene-part");

  constructor(private readonly ctx: ScreenContext) {
    this.node.setAttribute("role", "log");
    this.node.setAttribute("aria-live", "polite");
    this.node.setAttribute("aria-relevant", "additions");
    this.node.tabIndex = 0;   // so the keys can scroll it
  }

  clear(): void {
    this.node.replaceChildren();
  }

  /** What is added from here on is another scene's. Those before it stay over it. */
  begin(): void {
    this.part.classList.add("old");
    this.part = el("div", "scene-part");
    this.node.append(this.part);
    this.last = undefined;
  }

  /** Adds these and brings the first of them into view: the last when they all fit. */
  add(lines: readonly Line[], following: Following | null = null, heads: ReadonlyMap<string, WordId> = new Map()): void {
    for (const old of Array.from(this.part.children)) old.classList.add("old");
    const made = lines.flatMap((l) => {
      const head = heads.get(l.line);
      const node = lineNode(this.ctx, l, !head && sameVoice(l, this.last), following);
      this.last = l;
      return head ? [el("h2", "home-part", this.ctx.word(head)), node] : [node];
    });
    this.put(made);
  }

  /** What went in the stores and what came out, after the last line. */
  moved(amounts: readonly Gain[]): void {
    if (amounts.length === 0) return;
    const list = goodsList(this.ctx, "goods moved", amounts);
    const more = this.moreBelow();   // lines still to be read: they stay where they are
    this.part.append(list);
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
    this.part.append(...nodes);
    const first = nodes[0];
    if (first) this.node.scrollTop = first.offsetTop - 8;   // the browser stops at the end of the scroll
  }

}

/** What went in the stores on one row, and what came out on another. Which is which a screen reader is told in words. */
export function goodsList(ctx: ScreenContext, cls: string, amounts: readonly Gain[]): HTMLElement {
  const list = el("ul", cls);
  for (const out of [false, true]) {
    const items = amounts.filter((a) => a.out === out).map((a) => `${a.n} ${a.item}`).join(", ");
    if (!items) continue;
    const seen = el("span", "", items);
    seen.setAttribute("aria-hidden", "true");
    const row = el("li", out ? "out" : "in");
    row.append(seen, el("span", "heard-only", ctx.word(out ? "spent" : "gained", { items })));
    list.append(row);
  }
  return list;
}

/** One line, with who says it over it unless the line before was theirs too, and what was brought under it. */
export function lineNode(ctx: ScreenContext, line: Said, same: boolean, following: Following | null = null): HTMLElement {
  const node = saidNode(ctx, line, same, following);
  if (line.brought) node.append(goodsList(ctx, "goods moved", line.brought));
  return node;
}

function saidNode(ctx: ScreenContext, line: Line, same: boolean, following: Following | null): HTMLElement {
  const node = el("div", `said ${line.voice}`);
  node.dataset.line = line.line;
  if (!same) node.append(whoSays(ctx, line));
  else node.classList.add("same");
  const words = el("p", "words");
  if (line.struck) {
    const drawn = el("s", "", line.text);
    drawn.setAttribute("aria-hidden", "true");
    words.append(drawn, el("span", "heard-only", ctx.word("struck", { text: line.text })));
  } else if (following && line.leads) {   // what is waiting, tapped anywhere (SC54)
    const go = leads(ctx, following.view, line.leads);
    if (go) { node.append(rowOf(line.text, () => { following.went(go); })); return node; }
    words.textContent = line.text;
  } else if (following && line.links.length > 0) {
    const only = line.links.length === 1 ? leads(ctx, following.view, line.links[0]!) : null;
    if (only) { node.append(rowOf(line.text, () => { following.went(only); })); return node; }
    words.append(...linked(ctx, following.view, line.text, line.links, following.went));
  } else words.textContent = line.text;
  node.append(words);
  return node;
}

/** A line that names one thing is tapped anywhere. */
function rowOf(text: string, tapped: () => void): HTMLElement {
  const node = el("button", "goes", text);
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); tapped(); });
  opens(node);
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
