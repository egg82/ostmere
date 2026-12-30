// Edits that aren't saved: the steps undo goes back through, and what is kept when the player leaves. A draft remembers the saved mix
// it was made from, so that one changed elsewhere since is never written over unasked.
import { firstTown, NEW_TOWN } from "./editor/town";
import type { View } from "../shell/screen";
import { alike, anothers, holds, kept, keyOf, linesOf, mayRun, refOf, type Part } from "./shares";

const MOST_STEPS = 60;
const KEY = "ostmere.mix-drafts";
const TUNED = "ostmere.mix-tuned";

export interface Draft {
  readonly from: readonly Part[];
  readonly steps: readonly (readonly Part[])[];
  readonly now: readonly Part[];
  /** Whose row it was last edited on. */
  readonly owner?: string | undefined;
  /** What was last sent to be saved from it, under the mix's id or a new one: a saved mix that reads so is the player's own. */
  readonly sent?: Saved | undefined;
  /** What was sent before that and isn't known to have landed, oldest first: its answer may be all that was lost. */
  readonly earlier?: readonly Saved[] | undefined;
}

export type Saved = Pick<View["mixes"][number], "mix" | "parts">;

export const fresh = (saved: readonly Part[]): Draft => ({ from: saved, steps: [], now: saved });
export const edited = (d: Draft): boolean => !alike(d.from, d.now);

/** `going` is the same press or drag as the step before it, and undo takes them back together. */
export function stepped(d: Draft, now: readonly Part[], going: boolean): Draft {
  if (JSON.stringify(now) === JSON.stringify(d.now)) return d;
  return { ...d, now, steps: going ? d.steps : [...d.steps, d.now].slice(-MOST_STEPS) };
}

export const undone = (d: Draft): Draft => (d.steps.length === 0 ? d : { ...d, now: d.steps.at(-1)!, steps: d.steps.slice(0, -1) });

/** Without these: their share goes to the rest in proportion, or to the idle time where nothing is left (versions.py _hands_only). */
function without(parts: readonly Part[], out: (p: Part) => boolean): readonly Part[] {
  const rest = parts.filter((p) => !out(p));
  if (rest.length === parts.length) return parts;
  const sum = (of: readonly Part[]): number => of.reduce((n, p) => n + p.share, 0);
  const total = sum(parts), had = sum(rest);
  const given = rest.map((p) => (had ? Math.floor(p.share * total / had) : p.share));
  const spare = had ? total - given.reduce((n, s) => n + s, 0) : 0;
  return rest.map((p, i) => ({ ...p, share: given[i]! + (i < spare ? 1 : 0) }));
}

type Store = Pick<Storage, "getItem" | "setItem">;

export class Drafts {
  private readonly by: Map<string, Draft>;
  private readonly last = new Map<string, string>();
  /** The drafts that have landed since the editor last looked: the mix each was of, and the mix its save is in. */
  readonly went = new Map<string, string>();

  /** `store` is null where the browser keeps nothing: then a draft lasts as long as the page. */
  constructor(private readonly store: Store | null) {
    this.by = new Map(read(store));
  }

  /** The mix's draft, or the saved mix as it is. One with nothing in it follows the saved mix. */
  of(mix: string, saved: readonly Part[]): Draft {
    const d = this.by.get(mix);
    return d && (edited(d) || d.steps.length > 0 && alike(d.from, saved)) ? d : fresh(saved);
  }

  /** The saved mix isn't what the draft was made from. */
  elsewhere(mix: string, saved: readonly Part[]): boolean {
    const d = this.of(mix, saved);
    return edited(d) && !alike(d.from, saved);
  }

  /** The job of the mix that was tuned last, whose row opens on arrival. */
  tuned(mix: string): string | null {
    try {
      return (JSON.parse(this.store?.getItem(TUNED) ?? "{}") as Record<string, string>)[mix] ?? this.last.get(mix) ?? null;
    } catch {
      return this.last.get(mix) ?? null;
    }
  }

  tune(mix: string, part: string): void {
    this.last.set(mix, part);
    try {
      this.store?.setItem(TUNED, JSON.stringify(Object.fromEntries(this.last)));
    } catch { /* the store is full or shut */ }
  }

  has(mix: string): boolean {
    const d = this.by.get(mix);
    return d !== undefined && edited(d);
  }

  /** What the mix's draft has in it that isn't saved: none where it has no job. */
  work(mix: string): Part[] {
    return this.has(mix) ? kept(this.by.get(mix)!.now) : [];
  }

  sending(mix: string, sent: Saved): void {
    const d = this.by.get(mix) ?? fresh(sent.parts), was = d.sent;
    const other = was && (was.mix !== sent.mix || !alike(was.parts, sent.parts));
    this.keep(mix, { ...d, sent, earlier: other ? [...(d.earlier ?? []), was] : d.earlier });
  }

  /** All that is in the draft has been sent: while the answer is out there is nothing to save. */
  onItsWay(mix: string): boolean {
    const d = this.by.get(mix);
    return d?.sent !== undefined && alike(d.sent.parts, d.now);
  }

  /** A draft whose save is in the saved mixes is done, answered or not. What was edited since stays, made from what was saved. */
  landed(mixes: View["mixes"]): void {
    for (const [mix, { sent, earlier, ...d }] of [...this.by]) {
      const all = sent ? [...(earlier ?? []), sent] : [];
      let at = all.length - 1;
      while (at >= 0 && !mixes.some((m) => m.mix === all[at]!.mix && alike(m.parts, all[at]!.parts))) at--;
      if (at < 0) continue;
      const done = all[at]!, later = all.slice(at + 1);
      this.drop(mix);
      this.went.set(mix, done.mix);
      if (!alike(d.now, done.parts)) this.keep(done.mix, { ...d, from: done.parts, sent: later.pop(), earlier: later });
    }
  }

  /** Drops from each draft what the saved mix hasn't got and can't come in any more: a job that no mix can take, and a job or a mix
   * that the draft's row can't. */
  fit(view: Pick<View, "cards" | "mixes" | "days">): void {
    this.landed(view.mixes);
    const shut = new Set(view.cards.filter((c) => !c.mixable).map((c) => c.card));
    for (const [mix, d] of this.by) {
      const day = rowOf(view, mix, d.owner);
      const saved = new Set((mix === "" ? linesOf(view, day) : view.mixes.find((m) => m.mix === mix)?.parts ?? []).map((p) => keyOf(refOf(p))));
      const barred = (p: Part): boolean => p.kind === "card" ? shut.has(p.card) || anothers(view, day, p.card) : !mayRun(view, day, p.mix);
      const fitted = (parts: readonly Part[]) => without(parts, (p) => !saved.has(keyOf(refOf(p))) && barred(p));
      const next = { ...d, from: fitted(d.from), steps: d.steps.map(fitted), now: fitted(d.now) };
      if (JSON.stringify(next) !== JSON.stringify(d)) this.keep(mix, next);
    }
  }

  /** What was sent from it stays noted, whatever it is edited to, until it lands or the draft is dropped. */
  keep(mix: string, d: Draft): void {
    const was = this.by.get(mix);
    this.by.set(mix, { sent: was?.sent, earlier: was?.earlier, ...d });
    this.write();
  }

  drop(mix: string): void {
    this.by.delete(mix);
    this.write();
  }

  /** A new mix begun on this day, or on nobody's in particular, is left for the town's work (SC41). */
  leave(owner: string): void {
    const by = this.by.get("")?.owner;
    if (by === undefined || by === owner) this.drop("");
  }

  private write(): void {
    try {
      this.store?.setItem(KEY, JSON.stringify([...this.by].filter(([, d]) => edited(d) || d.sent)));
    } catch { /* the store is full or shut: the draft lasts as long as the page */ }
  }
}

/** The row the draft was edited on, or else a crew's whose day names the mix, or else the player's. */
function rowOf(view: Pick<View, "mixes" | "days">, mix: string, owner: string | undefined): View["days"][number] {
  const names = (d: View["days"][number]): boolean => [d.active, ...d.rules.map((r) => (r.kind === "mix" ? r.mix : null))]
    .some((m) => m !== null && holds(view.mixes, m, mix));
  // a town mix that isn't made yet takes what the first one takes
  return view.days.find((d) => d.owner === owner) ?? (owner === NEW_TOWN ? firstTown(view) : undefined) ?? view.days.find((d) => d.kind === "crew" && names(d)) ?? view.days[0]!;
}

function read(store: Store | null): [string, Draft][] {
  try {
    return JSON.parse(store?.getItem(KEY) ?? "[]") as [string, Draft][];
  } catch {
    return [];
  }
}

/** Null where the browser refuses to keep anything. */
export function browserStore(): Storage | null {
  try {
    return window.localStorage ?? null;
  } catch {
    return null;
  }
}
