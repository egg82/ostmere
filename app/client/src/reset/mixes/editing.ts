// Whose day is open, which mix, and the draft of it: what the page draws and what it would send. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";
import { Drafts, edited, type Draft } from "./drafts";
import { nameOf } from "./facts";
import { partsShown, type Showing } from "./offered";
import { kept, keyOf, refOf, shareOf, type Ref } from "./shares";

type Mix = Wire["Mix"];
type Day = Wire["Day"];
const LONGEST_NAME = 40;
const NONE: Mix = { mix: "", name: "", parts: [], retired: null };

export interface Shown { ref: Ref; name: string; share: number; order: number | null; waste: Wire["Waste"] | null; gone: boolean; finished: boolean }

export class Editing {
  owner = "";
  showing: Showing = { kind: "mix" };
  /** The mix picked for somebody and not saved yet. */
  readonly picked = new Map<string, string>();

  constructor(public view: View, readonly drafts: Drafts, private readonly firstName: string) {}

  get day(): Day {
    return this.view.days.find((d) => d.owner === this.owner) ?? this.view.days[0]!;
  }

  get mix(): Mix {
    const id = this.picked.get(this.owner) ?? this.day.active;
    if (id === "") return NONE;
    return this.view.mixes.find((m) => m.mix === id) ?? this.view.mixes[0] ?? NONE;
  }

  /** A new mix, not saved. */
  get unsaved(): boolean {
    return this.mix === NONE;
  }

  /** A new mix goes to work only on a day that has none: nothing else would run. */
  private get goes(): boolean {
    return !this.view.mixes.some((m) => m.mix === this.day.active);
  }

  get draft(): Draft {
    return this.drafts.of(this.mix.mix, this.mix.parts);
  }

  /** The jobs in it that are finished, or gone for good. */
  get finished(): Ref[] {
    return this.mix.parts.flatMap((p) => (p.kind === "card" && "finished" in p && p.finished ? [{ kind: p.kind, id: p.card }] : []));
  }

  /** The mix as edited still has the card that is gone, so it can't run. */
  get stopped(): boolean {
    const { retired } = this.mix;
    const now = this.draft.now;
    return retired !== null && (shareOf(now, { kind: "card", id: retired.id }) > 0 || now.some((p) => p.kind === "mix" && p.share > 0));
  }

  /** Who else has the mix the player runs, or has a rule for it, and the mixes that hold it. */
  get users(): { people: string[]; mixes: string[]; ruled: boolean } {
    const { view, mix, day } = this;
    const ruled = (d: Day): boolean => d.rules.some((r) => r.kind === "mix" && r.mix === mix.mix);
    const people = view.days.filter((d) => d.owner !== day.owner && (d.active === mix.mix || d.running === mix.mix || ruled(d))).map((d) => d.name);
    const mixes = view.mixes.filter((m) => m.parts.some((p) => p.kind === "mix" && p.mix === mix.mix)).map((m) => m.name);
    return { people, mixes, ruled: view.days.some(ruled) };
  }

  /** What saving would send, and what the forecast is asked about. */
  trying(): Action[] {
    const { mix, draft, day } = this;
    if (this.unsaved) {
      return kept(draft.now).length > 0 ? this.tryingAsNew(this.given) : [];
    }
    if (this.stopped) return [];
    return [
      ...(edited(draft) ? [{ kind: "save_mix", mix: mix.mix, name: null, parts: kept(draft.now) } as const] : []),
      ...(mix.mix !== day.active ? [{ kind: "run_mix", owner: day.owner, mix: mix.mix } as const] : []),
    ];
  }

  /** What a new mix is called until the player names it: today's name for the first, and after it its cards in order, with a number where another has that name. */
  get given(): string {
    const { view, mix } = this;
    if (view.mixes.length === 0) return this.firstName;
    const name = kept(this.draft.now).map((p) => nameOf(view, mix, refOf(p))).join(" + ").slice(0, LONGEST_NAME).trim();
    let n = 1;
    const said = (): string => (n === 1 ? name : `${name} ${n}`);
    while (view.mixes.some((m) => m.name === said())) n += 1;
    return said();
  }

  tryingAsNew(name: string): Action[] {
    const mix = freeId(this.view);
    return [{ kind: "save_mix", mix, name, parts: kept(this.draft.now) },
      ...(this.unsaved && this.goes ? [{ kind: "run_mix", owner: this.day.owner, mix } as const] : [])];
  }

  /** What `after` or the view says of the day is said of this mix: it runs, or was picked and no rule is over it. */
  runs(after: Wire["Preview"] | null): boolean {
    const { mix, day } = this;
    if (this.unsaved && !this.goes) return false;
    return day.running === mix.mix || after !== null && mix.mix !== day.active && day.running === day.active;
  }

  /** `after`: the server's word on the edit, whose waste then takes the place of today's. */
  tiles(after: Wire["Preview"] | null): Shown[] {
    const { view, mix, day } = this;
    const parts = this.draft.now;
    const runs = this.runs(after);
    const full = !runs ? [] : after ? after.rows_full.find((r) => r.owner === day.owner)?.full ?? [] : day.full;
    const over = new Set(this.finished.map(keyOf));
    return partsShown(view, mix, parts, this.showing).map((ref) => {
      const at = parts.findIndex((p) => keyOf(refOf(p)) === keyOf(ref));
      const waste = ref.kind === "card" ? full.find((w) => w.card === ref.id) ?? null : null;
      return { ref, name: nameOf(view, mix, ref), share: shareOf(parts, ref), order: at < 0 ? null : at, gone: mix.retired?.id === ref.id, finished: over.has(keyOf(ref)), waste };
    });
  }
}

/** The page's own id for a new mix, one that no mix has. */
function freeId(view: View): string {
  let n = view.mixes.length + 1;
  while (view.mixes.some((m) => m.mix === `mix_${n}`)) n += 1;
  return `mix_${n}`;
}
