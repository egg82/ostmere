// A bar that a press began before its answer: the server sets its pace right, and it goes on from where it stands, never back, until
// the job begins anew. Kept by the job, since its tile may be made again meanwhile.
import type { Actions } from "../shell/actions";
import type { ScreenContext } from "../shell/screen";
import { type Job, shareDone } from "../work/facts";

/** As it was last drawn, in the page's own milliseconds: the story's clock steps back at a slow answer. `told`: how much of it the server last said was done; null while only the page has said so. */
interface Lead { from: number; at: number; ends: number; told: number | null }

const kept = new WeakMap<Actions, Map<string, Lead>>();
function leads(ctx: ScreenContext): Map<string, Lead> {
  let all = kept.get(ctx.actions);
  if (!all) kept.set(ctx.actions, all = new Map());
  return all;
}

export const noLead = (ctx: ScreenContext, card: Job): void => { leads(ctx).delete(card.card); };

/** How much of the bar is drawn as done now, of one. */
export function shareShown(ctx: ScreenContext, card: Job, ends: number): number {
  const now = ctx.press.now(), share = shareDone(card, ctx.now()), all = leads(ctx);
  const theirs = card.card === "" || ctx.actions.told?.cards.some((c) => c === card) === true;
  const last = all.get(card.card), was = last?.told && share < last.told / 2 ? undefined : last;
  if (theirs && !was) { all.delete(card.card); return share; }
  const goes = was ? was.from + (1 - was.from) * Math.min(1, (now - was.at) / Math.max(1, was.ends - was.at)) : share;
  const from = theirs ? Math.max(share, goes) : goes;   // the page's own share goes by whole seconds, and would run ahead
  all.set(card.card, { from, at: now, ends: was && !theirs ? was.ends : now + Math.max(0, ends - ctx.now()) * 1000, told: theirs ? share : null });
  return from;
}
