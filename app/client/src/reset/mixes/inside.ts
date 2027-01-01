// What is inside a mix, which may hold other mixes. However many hold a mix, it is gone through once: the ways to it can double with every
// layer.
import type { Wire } from "../../api/reset";
import type { Part } from "./shares";

type Mixes = readonly Wire["Mix"][];
type Job = Extract<Wire["Mix"]["parts"][number], { kind: "card" }>;

/** The parts of this mix as it is saved: none where there is no such mix. */
export const partsOf = (mixes: Mixes, mix: string | null | undefined): Wire["Mix"]["parts"] => mixes.find((m) => m.mix === mix)?.parts ?? [];

/** The jobs of these parts in their order, a mix among them read where it first stands. `seen` has every mix gone through. */
export function jobsIn(mixes: Mixes, parts: readonly Part[], seen = new Set<string>()): Job[] {
  return parts.flatMap((p) => {
    if (p.kind === "card") return [p];
    if (seen.has(p.mix)) return [];
    seen.add(p.mix);
    return jobsIn(mixes, partsOf(mixes, p.mix), seen);
  });
}

/** The jobs of this mix as it is saved. */
export const jobsOf = (mixes: Mixes, mix: string, seen = new Set<string>()): Job[] => jobsIn(mixes, partsOf(mixes, mix), seen.add(mix));

/** What `sum` makes of a mix, whose parts it is given with what it made of a mix inside. A mix that is inside itself, which the game never
 * saves, counts as `ring` there, and from then on each way is gone by itself. */
export function summed<T>(mixes: Mixes, ring: T, sum: (parts: readonly Part[], of: (mix: string) => T) => T): (mix: string, way?: readonly string[]) => T {
  const known = new Map<string, T>();
  let ringed = false;
  return function of(mix, way = []): T {
    if (way.includes(mix)) { ringed = true; return ring; }
    if (known.has(mix)) return known.get(mix)!;
    const made = sum(partsOf(mixes, mix), (held) => of(held, [...way, mix]));
    if (!ringed) known.set(mix, made);
    return made;
  };
}
