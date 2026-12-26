// Whose day is open, which mix, and the draft of it: what the page draws and what it would send. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";
import { Drafts, edited, type Draft } from "./drafts";
import { nameOf } from "./facts";
import { kept, keyOf, mayRun, refOf, shareOf, type Ref } from "./shares";

type Mix = Wire["Mix"];
type Day = Wire["Day"];
const LONGEST_NAME = 40;
const NONE: Mix = { mix: "", name: "", parts: [], retired: null };

export class Editing {
  owner = "";
  /** What the player has called the new mix. */
  named: string | null = null;
  /** The mix picked for somebody and not saved yet. */
  readonly picked = new Map<string, string>();

  constructor(public view: View, readonly drafts: Drafts, private readonly firstName: string) {}

  get day(): Day {
    return this.view.days.find((d) => d.owner === this.owner) ?? this.view.days[0]!;
  }

  get mix(): Mix {
    const id = this.picked.get(this.owner) ?? this.day.active;
    if (id === "") return NONE;
    return this.view.mixes.find((m) => m.mix === id) ?? this.view.mixes.find((m) => mayRun(this.view, this.day, m.mix)) ?? NONE;
  }

  /** A new mix, not saved. */
  get unsaved(): boolean {
    return this.mix === NONE;
  }

  /** Saving puts a mix to work only on a day that has none: nothing else would run. */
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

  /** What saving sends. It puts no mix to work, but for the first of a day. */
  saving(): Action[] {
    const { mix, draft } = this;
    if (this.unsaved) {
      return kept(draft.now).length > 0 ? this.savingAsNew(this.name) : [];
    }
    if (this.stopped) return [];
    return edited(draft) ? [{ kind: "save_mix", mix: mix.mix, name: null, parts: kept(draft.now) }, ...this.work(mix.mix)] : [];
  }

  /** What the forecast is asked: the mix, as edited or as saved, as if it were on. Nothing to try is the mix that is on, as saved.
   * `null`: there is no such thing to ask about. */
  trying(saved: boolean): Action[] | null {
    const { mix, draft, day } = this;
    if (this.stopped || this.unsaved && (saved || kept(draft.now).length === 0)) return null;
    const id = this.unsaved ? freeId(this.view) : mix.mix;
    const save: Action[] = saved ? [] : [{ kind: "save_mix", mix: id, name: this.unsaved ? this.name : null, parts: kept(draft.now) }];
    return [...save, ...(day.running === id ? [] : [{ kind: "run_mix", owner: day.owner, mix: id } as const])];
  }

  /** The new mix's name: the one the player gave, or else the one it would be given. */
  get name(): string {
    return this.unsaved ? this.named ?? this.given : this.mix.name;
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

  private work(mix: string): Action[] {
    return this.goes ? [{ kind: "run_mix", owner: this.day.owner, mix }] : [];
  }

  savingAsNew(name: string): Action[] {
    const mix = freeId(this.view);
    return [{ kind: "save_mix", mix, name, parts: kept(this.draft.now) },
      ...this.work(mix)];
  }
}

/** The page's own id for a new mix, one that no mix has. */
function freeId(view: View): string {
  let n = view.mixes.length + 1;
  while (view.mixes.some((m) => m.mix === `mix_${n}`)) n += 1;
  return `mix_${n}`;
}
