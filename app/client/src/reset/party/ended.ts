// How a job ended: which outcome came, its line, who was hurt and for how long (SC31). It stands on the card, open or closed, for as long
// as the server tells of it; a job whose card has gone has a row of its own.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { face } from "../scene/face";
import { sameVoice } from "../scene/play";
import { lineNode } from "../scene/saying";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

type Ended = Wire["Ended"];

/** After the opening a job's words have been on screen once the last of them has: the server keeps them until it hears so. */
function heard(ctx: ScreenContext, e: Ended, last: Element): void {
  const seen = new IntersectionObserver((entries) => {
    if (document.visibilityState === "hidden" || !entries.some((x) => x.isIntersecting)) return;
    seen.disconnect();
    ctx.actions.look({ talk_ids: e.lines.map((l) => l.line) }).catch(() => undefined);   // one that doesn't arrive comes again
  }, { threshold: 1 });
  seen.observe(last);
}

function endedNode(ctx: ScreenContext, view: View, e: Ended): HTMLElement {
  const node = el("section", e.hurts.length > 0 ? "ended hurt" : "ended");
  const title = el("p", "ended-title");
  title.append(el("span", "part-title", ctx.word("result")), ...(e.result === null ? [] : [" ", el("b", "ended-as", e.result.name)]));
  const hurts = el("ul", "hurts");
  for (const h of e.hurts) {
    const row = el("li", "hurt-one");
    const words = el("span", "hurt-words");
    words.append(el("span", "person-name", h.name), " ");
    if (h.bed_until > ctx.now()) words.append(el("span", "hurt-until", ctx.word("hurt", { t: span(h.bed_until - ctx.now()) })));
    row.append(face(ctx.art, h.person, view.people.find((p) => p.person === h.person)?.face ?? null, h.name), words);
    hurts.append(row);
  }
  const lines = e.lines.map((l, i) => lineNode(ctx, l, sameVoice(l, e.lines[i - 1]), { view, went: (go) => { go(); } }));
  node.append(title, ...lines, ...(e.hurts.length > 0 ? [hurts] : []));
  if (view.opened === null && e.unheard && lines.length > 0) heard(ctx, e, lines[lines.length - 1]!);
  return node;
}

/** The jobs that ended with something to tell. One that a tap finished has had its scene, and nothing more. */
export const told = (view: View): Ended[] => view.ended.filter((e) => e.result !== null || e.lines.length + e.hurts.length > 0);

/** How this card's jobs ended. */
export const endedNodes = (ctx: ScreenContext, view: View, card: string): HTMLElement[] =>
  told(view).filter((e) => e.card === card).map((e) => endedNode(ctx, view, e));

/** What the jobs of the opening said, by itself: the card's name and "What happened" stand over one with more to tell. */
export const saidNodes = (ctx: ScreenContext, view: View): HTMLElement[] =>
  told(view).flatMap((e) => (e.result === null && e.hurts.length === 0
    ? e.lines.map((l, i) => lineNode(ctx, l, sameVoice(l, e.lines[i - 1]), { view, went: (go) => { go(); } })) : [endedNode(ctx, view, e)]));

/** The jobs that ended and took their card with them. */
export function goneNodes(ctx: ScreenContext, view: View): HTMLElement[] {
  return told(view).filter((e) => !view.cards.some((c) => c.card === e.card && c.group !== null)).map((e) => {
    const row = el("li", "work-card marked");
    const box = el("div", "card-ended");
    box.append(endedNode(ctx, view, e));
    row.append(el("h3", "gone-name card-name", e.name), box);
    return row;
  });
}
