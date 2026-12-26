// The player's mixes as the page edits them: the first-mix offer, a card joining or leaving with a real share (the editor), and the
// decisions that save an edit. Shares always add up to Scales.bp and none is ever zero; whether the server takes the
// mix is still the server's call (a 422 is the answer).
import type { CardShare, Decision, Mix, View } from "../../api/types";
import type { Catalog } from "../page/catalog";
import { repointAll, ruled } from "../rules/orders";
import { UI } from "../page/text";

/** The smallest share a divider can leave a card with: 1%. A card is in the mix with a real share, or not in it. */
export const MIN_SHARE_BP = 100;

/** The mix the hands run now: a rule's while its condition holds, else the player's own (view.running_mix_id). */
export function runningMix(view: View): Mix | null {
  return view.mixes.find((m) => m.id === view.running_mix_id) ?? null;
}

export function cardShares(mix: Mix): CardShare[] {
  return mix.components.flatMap((c) => (c.kind === "card_share" ? [c] : []));
}

/** The mix holds a card no longer in play (retired or completed). */
export function holdsGoneCard(mix: Mix, view: View): boolean {
  return cardShares(mix).some((c) => !view.cards.some((v) => v.card === c.card));
}

/** The mix as Save will have to send it: without the cards no longer in play, their shares back to the rest; null when none is left. */
export function withoutGone(mix: Mix, view: View, bp: number): Mix | null {
  let out = mix;
  for (let i = out.components.length - 1; i >= 0; i--) {
    const c = out.components[i];
    if (c?.kind === "card_share" && !view.cards.some((v) => v.card === c.card)) {
      if (out.components.length < 2) return null;
      out = dropComponent(out, i, bp);
    }
  }
  return out;
}

export function holdsCard(mix: Mix, card: string): boolean {
  return mix.components.some((c) => c.kind === "card_share" && c.card === card);
}

export function shares(mix: Mix): number[] {
  return mix.components.map((c) => c.share_bp);
}

export function withShares(mix: Mix, next: number[]): Mix {
  return { ...mix, components: mix.components.map((c, i) => ({ ...c, share_bp: next[i] ?? c.share_bp })) };
}

/** Which cards and sub-mixes, in order: two mixes of the same shape differ only in their shares. */
export function shapeOf(mix: Mix | null): string {
  return mix ? mix.components.map((c) => (c.kind === "card_share" ? `c:${c.card}` : `m:${c.mix_id}`)).join("|") : "";
}

/** `total` split over `weights` in proportion, whole numbers adding up exactly, the remainder to the first. */
export function apportion(weights: number[], total: number): number[] {
  const sum = weights.reduce((a, b) => a + b, 0);
  if (weights.length === 0) return [];
  const out = weights.map((w) => (sum > 0 ? Math.floor((w * total) / sum) : Math.floor(total / weights.length)));
  out[0] = (out[0] ?? 0) + total - out.reduce((a, b) => a + b, 0);
  return out;
}

/** Parts as whole percents that come to 100, by the server's rule for a day's lines: the largest remainders get what rounding down
 *  leaves, a tie goes to the part that stands first, and no part is rounded to nothing. */
export function percents(weights: readonly number[]): number[] {
  const sum = weights.reduce((a, b) => a + b, 0);
  if (sum <= 0) return weights.map(() => 0);
  const out = weights.map((w) => Math.floor((w * 100) / sum));
  const lost = (i: number): number => weights[i]! * 100 - out[i]! * sum;
  const left = 100 - out.reduce((a, b) => a + b, 0);
  for (const i of weights.map((_, n) => n).sort((a, b) => lost(b) - lost(a)).slice(0, left)) out[i]! += 1;
  weights.forEach((w, i) => {
    if (w > 0 && out[i] === 0) { out[out.indexOf(Math.max(...out))]! -= 1; out[i] = 1; }
  });
  return out;
}

/** A card joins with an equal slice taken from the others: two at a half and one more become three at a third. */
export function joinCard(mix: Mix, card: string, bp: number): Mix {
  const n = mix.components.length + 1;
  const mine = Math.floor(bp / n);
  const rest = apportion(shares(mix), bp - mine);
  return { ...mix, components: [...withShares(mix, rest).components, { kind: "card_share", card, share_bp: mine }] };
}

/** A component leaves; its share goes back to the others in proportion. */
export function dropComponent(mix: Mix, index: number, bp: number): Mix {
  const kept = mix.components.filter((_, i) => i !== index);
  return { ...mix, components: withShares({ ...mix, components: kept }, apportion(kept.map((c) => c.share_bp), bp)).components };
}

/** The first mix's cards, while the view offers it (contract/): the feature is in and no mix exists yet. */
export function firstMixOffer(view: View, catalog: Catalog): string[] | null {
  const offer = catalog.content.first_mix;
  if (view.mixes.length > 0 || !catalog.unlocked(view, "feature", offer.feature)) return null;
  const present = new Set(view.cards.map((c) => c.card));
  const ids = offer.card_ids.filter((id) => present.has(id));
  return ids.length > 0 ? ids : null;
}

/** What else names a saved mix, so deleting it would be refused: an order or queue entry, or another mix. */
export function mixNamedBy(view: View, id: string): "order" | "nested" | null {
  const names = (v: { kind: string; mix_id?: string }) => v.kind === "switch_mix" && v.mix_id === id;
  if (view.orders.some((o) => names(o.then)) || view.queue.some((q) => names(q.verb))) return "order";
  if (nested(view, id)) return "nested";
  return null;
}

function nested(view: View, id: string): boolean {
  return view.mixes.some((m) => m.id !== id && m.components.some((c) => c.kind === "sub_mix" && c.mix_id === id));
}

/** The save holds Content.limits.max_mixes mixes: no new one is offered. */
export function mixesFull(catalog: Catalog, view: View): boolean {
  return view.mixes.length >= catalog.content.limits.max_mixes;
}

/**
 * Saving an edit made from `from` (the saved mix the editor opened on): the edit under its name. A new name with
 * `asNew` false replaces `from`: the rules that ran it run the new name, and `from` is deleted after when nothing else
 * names it; with `asNew`, `from` stays. Saving never changes which mix runs: a new or another saved mix is run from
 * the Mixes list, and the player's own mix renamed stays the player's own under its new name.
 */
export function saveDecisions(view: View, edited: Mix, from: string | null, asNew: boolean): Decision[] {
  const out: Decision[] = [{ kind: "save_mix", mix: edited }];
  const renamed = !asNew && from !== null && from !== edited.id;
  if (renamed && ruled(view, from)) out.push({ kind: "set_orders", orders: repointAll(view, from, edited.id) });
  if (renamed && from === view.active_mix_id) out.push({ kind: "switch_mix", mix_id: edited.id });
  if (renamed && !nested(view, from) && !queued(view, from)) out.push({ kind: "delete_mix", mix_id: from });
  if (from === null && view.active_mix_id === null && view.mixes.length === 0) out.push({ kind: "switch_mix", mix_id: edited.id });   // the first mix ever saved runs: nothing else was running
  return out;
}

function queued(view: View, id: string): boolean {
  return view.queue.some((q) => q.verb.kind === "switch_mix" && q.verb.mix_id === id);
}
