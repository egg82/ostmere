// What the editor draws of a mix, worked out from the view, the draft and the two forecasts: its rows, what stands past them, and
// what the head says of which mix is on.
import type { Wire } from "../../../api/reset";
import type { ScreenContext, View } from "../../shell/screen";
import { restLines } from "./after";
import { makes, skillsOf, storeLine, takes, type Line, type Sides, type Was, unhad } from "./does";
import { edited, type Draft } from "../drafts";
import type { Editing } from "../editing";
import { idleIn, idlePercent, nameOf, noMixOn, rowWaits, stalled } from "../facts";
import { byRule } from "../list/list";
import { afterRule, ruleAhead } from "../../queue/entries";
import type { Row } from "./rows";
import { counted, HALF, kept, keyOf, refOf, shareOf, townMixOf, wholes, WHOLE, type Ref } from "../shares";
import { dayHurt } from "../../party/hurt";

type Preview = Wire["Preview"] | null;

/** What of somebody else's day is idle where their mix isn't what says it: none of it under a job that has them, and under a crew's lines
 *  what those and the claims leave (810, 811). Null where the mix says. */
export function dayIdle(view: View, day: View["days"][number], seeded: Draft | null): number | null {
  if (day.owner === view.days[0]?.owner) return null;
  if (day.job !== null) return 0;
  const left = (lines: readonly { share: number }[]): number => Math.max(0, WHOLE - [...lines, ...day.claims].reduce((sum, line) => sum + line.share, 0));
  // the day's lines as the mix's rows (818): once they are edited, the mix says
  if (seeded) return edited(seeded) ? null : left([...seeded.now, ...day.job_parts.filter((l) => !seeded.from.some((p) => p.kind === "card" && p.card === l.card))]);
  // a day with no mix is its lines and jobs
  const bare = day.active === null && day.running === null && day.job_parts.length > 0;
  return day.crew_has !== null || bare ? left(day.job_parts) : null;
}

/** What the idle row says, in whole percents: of a day that isn't all the mix's (`dayIdle`), what is left of it, else of the mix. */
export function idleSaid(day: number | null, parts: Editing["draft"]["now"], mix: ReturnType<typeof idleIn>): number {
  if (day === null) return idlePercent(parts, mix);
  return day < HALF ? 0 : Math.round(day / 100);
}

/** The name over the mix being edited. A town mix with nothing set, as saved and as edited, has none and is no new mix: its idle row
 *  says what its people do (SC41). */
export function headName(ctx: ScreenContext, now: Editing, foreseen: Preview): string {
  const { view, day, mix, draft } = now, nothing = kept(draft.now).length === 0;
  if (now.town && nothing && kept(mix.parts).length === 0) return "";
  if (now.onTown) return townMixOf(view, day)?.name ?? ctx.word("town_mix");
  return (now.unsaved && nothing ? "" : now.nameIn(foreseen)) || ctx.word("new_mix");
}

/** What of a town mix's set shares nothing set can take, in whole percents, of the mix that runs as saved: an edit's isn't known until it
 *  is saved, and none is said. Null: the day is no town mix's. */
export function townIdle(now: Editing): number | null {
  const { town, mix, draft } = now;
  if (!town) return null;
  return edited(draft) || town.running !== mix.mix || (town.idle ?? 0) < HALF ? 0 : Math.round(town.idle! / 100);
}

/** "on now" of the mix being edited, or which other one is. Nothing while none of theirs is on. */
export function stateOf(ctx: ScreenContext, now: Editing): string {
  const { view, day, mix } = now;
  const towns = now.onTown ? townMixOf(view, day)?.running ?? null : null;
  if (now.onTown && towns === null && day.job === null && day.crew_has === null) return ctx.word("town_open");
  const other = view.mixes.find((m) => m.mix === (day.running ?? day.active ?? towns));
  if (noMixOn(day) || other?.retired) return "";   // a stopped mix is never on (SC43)
  const down = dayHurt(ctx, view, day);
  if (day.running === mix.mix) return down ? "" : [ctx.word("rule_on"), ...byRule(ctx, day)].join(", ");
  if (other === mix) return down ? "" : ctx.word("rule_on");
  const rule = ruleAhead(day);
  if (rule !== null && day.active === mix.mix) return down ? "" : afterRule(ctx, rule);
  return other && !down ? ctx.word("mix_on_now", { mix: other.name }) : "";
}

export function shown(ctx: ScreenContext, now: Editing, saved: Preview, after: Preview, pending: boolean, tuned: string | null) {
  const { view, mix, day, draft } = now;
  const running = day.running === mix.mix;
  // What stood before is worked out as the edit is (SC40): the mix as saved, foretold. Of the mix that is on, the view stands until
  // that answer is in.
  // An untouched new mix is the day's own lines, so the day as it stands is what it was.
  const was: Was = now.untouched ? "view" : now.unsaved ? null : running ? saved ?? "view" : saved;
  const sides: Sides = { view, owner: day.owner, was, after: edited(draft) || now.unsaved ? after : running ? null : saved, pending };
  const skills: Sides = !edited(draft) && running ? { ...sides, was: after, after } : sides;
  const bar = day.owner !== view.days[0]?.owner ? null : after?.bar ?? (running ? view.bar : null);
  const counts = counted(draft.now, now.aside), idle = idleIn(view, bar, counts);
  const refs = draft.now.map(refOf);
  const open = refs.map(keyOf).find((k) => k === tuned) ?? (refs[0] ? keyOf(refs[0]) : null);
  const over = new Set(now.finished.map(keyOf));
  const lines = (ref: Ref, isOpen: boolean): Line[] => {
    if (ref.kind !== "card") return [];
    const stores = makes(view, ref.id);
    const never = unhad(ctx, view, ref.id);
    if (!isOpen) return [...stores.slice(0, 1).map((s) => storeLine(ctx, sides, s, ref.id, true)), ...never].slice(0, 1);
    return [...stores.map((s) => storeLine(ctx, sides, s, ref.id, false)), ...never, ...takes(ctx, sides, ref.id).map((s) => storeLine(ctx, sides, s, ref.id, false)), ...skillsOf(ctx, skills, ref.id)];
  };
  const waits = rowWaits(ctx, view, day);
  const said = wholes(counts).parts.map((n, i) => (counts[i]!.share === draft.now[i]!.share ? n : Math.round(draft.now[i]!.share / 100))), asSaved = wholes(mix.parts).parts;
  const rows = refs.map((ref, order): Row => {
    const share = shareOf(draft.now, ref), isOpen = keyOf(ref) === open;
    const held = now.unsaved ? -1 : mix.parts.findIndex((p) => keyOf(refOf(p)) === keyOf(ref));
    const before = now.unsaved || shareOf(mix.parts, ref) === share ? said[order]! : asSaved[held] ?? 0;
    return {
      ref, order, share, said: said[order]!, was: before === said[order] ? null : before, open: isOpen, name: nameOf(view, mix, ref),
      gone: mix.retired?.id === ref.id, finished: over.has(keyOf(ref)), empty: idle.empty[order]!, lines: lines(ref, isOpen), waits: ref.kind === "card" ? waits(ref.id) : [],
    };
  });
  const cards = refs.flatMap((r) => (r.kind === "card" ? [r.id] : []));
  const openCard = refs.find((r) => keyOf(r) === open && r.kind === "card")?.id ?? null;
  return { bar, idle, still: stalled(ctx, view, day, counts), open, rows, sides, ...restLines(ctx, sides, cards, openCard) };
}
