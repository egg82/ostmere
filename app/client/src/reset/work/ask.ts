// How much of the player's day a job gets, asked on its card with the keys of a share and when each would have it done; a press
// gives the share and starts it (765).
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { freeId } from "../mixes/editing";
import { landsIn } from "../mixes/facts";
import { Asking } from "../mixes/forecast";
import { KEYS, keyFace, OUT } from "../mixes/keys";
import { kept, withShare } from "../mixes/shares";
import { takesOut } from "../mixes/takeout";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { everyDay, keyShare, shareNow } from "./every/day";
import { throughLines } from "./every/through";
import type { Part } from "./parts";
import { sounds } from "../sound/press";

/** Somebody besides the player runs it, by choice or by a rule, or a mix that it is inside (773). */
function theirs(view: View, mix: string): boolean {
  const reached = new Set(view.days.slice(1).flatMap((d) => [d.active, d.running, ...d.rules.map((r) => (r.kind === "mix" ? r.mix : null))]));
  for (const name of reached) {
    for (const p of view.mixes.find((m) => m.mix === name)?.parts ?? []) if (p.kind === "mix") reached.add(p.mix);
  }
  return reached.has(mix);
}

/** The card's share put into the player's running mix: a copy of it where that one is theirs too. */
function startShare(view: View, card: string, share: number): Action {
  const [mine] = view.days;
  const mix = view.mixes.find((m) => m.mix === (mine?.running ?? mine?.active));
  const parts = kept(withShare(mix?.parts ?? [], { kind: "card", id: card }, share));
  return { kind: "start_share", card, mix: mix && !theirs(view, mix.mix) ? mix.mix : freeId(view), parts };
}

/** `keys`: which there are, in a hundred. `marked`: the one that stands for how things are, or null. */
export function askPart(ctx: ScreenContext, keys: readonly number[] = KEYS, marked: (card: Wire["Card"]) => number | null = () => null): Part {
  const node = el("section", "card-ask");
  const question = el("p"), row = el("div", "mt-keys");
  let shown: { card: Wire["Card"]; view: View } | null = null;
  /** What the times on the keys answer: each asking costs the server, so a redraw with the same asks nothing. Null: to be asked. */
  let asked: string | null = null;
  let sheet: Element | null = null;
  const doing = new Doing(ctx, () => { node.setAttribute("aria-busy", String(doing.busy)); });
  // one request answers for all the keys, so that their times come in together
  const times = new Asking<Wire["Times"]>((trying) => ctx.actions.times(shown!.card.card, trying), () => ctx.actions.open(), () => {
    timed.forEach(({ when }, i) => {
      const one = times.after?.whens[i];
      setText(when, one ? landsIn(ctx, one.lands_at, one) ?? "" : "");
    });
  });
  const made = keys.map((key) => {
    const b = el("button"), share = el("b", "", String(key)), when = el("span");
    b.type = "button";
    b.append(share, " ", when);
    b.addEventListener("click", () => {
      const none = !shown || key === OUT && !takesOut(ctx.press);
      sounds(b, none ? "refused" : key === OUT ? null : shown!.card.press);
      if (none) return;
      void doing.ask(startShare(shown!.view, shown!.card.card, keyShare(key))).then((got) => { if (got === "done") node.closest("dialog")?.close(); });
    });
    row.append(b);
    return { key, b, when };
  });
  const timed = made.filter(({ key }) => key !== OUT);
  const through = throughLines(ctx);
  row.setAttribute("role", "group");
  node.append(question, row, through.node, doing.said);
  return {
    node,
    said: doing.said,
    draw: ({ card, view }) => {
      shown = { card, view };
      doing.draw(view);
      node.hidden = !(card.share_ask || everyDay(card) && card.mixable);
      if (node.hidden) { asked = null; return; }
      if (!sheet) {
        sheet = node.closest("dialog");
        sheet?.addEventListener("close", () => { asked = null; });
      }
      setText(question, ctx.word("share_ask"));
      question.hidden = row.hidden = through.draw(view, everyDay(card) ? card.card : null);
      // an everyday job never ends, so no key says when; it is taken out only where it is in
      const every = everyDay(card), has = every ? shareNow(view, card.card) : 0;
      const trying = every ? [] : timed.map(({ key }) => startShare(view, card.card, keyShare(key)));
      const now = JSON.stringify([view.actions, trying]), ask = now !== asked;
      asked = now;
      made.forEach(({ key, b, when }) => {
        keyFace(ctx, key, b, b.querySelector("b")!);
        b.hidden = key === OUT && has === 0;
        b.setAttribute("aria-pressed", String((every ? (has > 0 && keyShare(key) === has) : marked(card) === key)));
        when.hidden = every || key === OUT;
      });
      if (ask && !every) times.try(trying);
    },
  };
}
