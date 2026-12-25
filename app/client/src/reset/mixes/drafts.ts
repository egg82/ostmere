// Edits that aren't saved: the steps undo goes back through, and what is kept when the player leaves. A draft remembers the saved mix
// it was made from, so that one changed elsewhere since is never written over unasked.
import { alike, type Part } from "./shares";

const MOST_STEPS = 60;
const KEY = "ostmere.mix-drafts";
const TUNED = "ostmere.mix-tuned";

export interface Draft {
  readonly from: readonly Part[];
  readonly steps: readonly (readonly Part[])[];
  readonly now: readonly Part[];
}

export const fresh = (saved: readonly Part[]): Draft => ({ from: saved, steps: [], now: saved });
export const edited = (d: Draft): boolean => !alike(d.from, d.now);

/** `going` is the same press or drag as the step before it, and undo takes them back together. */
export function stepped(d: Draft, now: readonly Part[], going: boolean): Draft {
  if (JSON.stringify(now) === JSON.stringify(d.now)) return d;
  return { ...d, now, steps: going ? d.steps : [...d.steps, d.now].slice(-MOST_STEPS) };
}

export const undone = (d: Draft): Draft => (d.steps.length === 0 ? d : { ...d, now: d.steps.at(-1)!, steps: d.steps.slice(0, -1) });

type Store = Pick<Storage, "getItem" | "setItem">;

export class Drafts {
  private readonly by: Map<string, Draft>;
  private readonly last = new Map<string, string>();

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

  keep(mix: string, d: Draft): void {
    this.by.set(mix, d);
    this.write();
  }

  drop(mix: string): void {
    this.by.delete(mix);
    this.write();
  }

  private write(): void {
    try {
      this.store?.setItem(KEY, JSON.stringify([...this.by].filter(([, d]) => edited(d))));
    } catch { /* the store is full or shut: the draft lasts as long as the page */ }
  }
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
