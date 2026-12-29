// Whose day is open, which mix, and the draft of it: what the page draws and what it would send. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";
import { inside } from "../shell/amounts";
import { Drafts, edited, fresh, type Draft } from "./drafts";
import type { Asking } from "./editor/ask";
import { firstTown, NEW_TOWN } from "./editor/town";
import { nameOf } from "./facts";
import { alike, asideOf, evenly, holds, joined, kept, keyOf, linesOf, ofTown, offers, past, refOf, shareOf, withShare, type Part, type Ref } from "./shares";

type Mix = Wire["Mix"];
type Day = Wire["Day"];
const NONE: Mix = { mix: "", name: "", parts: [], retired: null };

export class Editing {
  owner = "";
  /** What the player has called the new mix. */
  named: string | null = null;
  /** What the player has called the town mix that isn't made yet. */
  townName: string | null = null;
  /** Who is switched on for it. */
  townPeople: readonly string[] = [];
  /** The mix picked for somebody and not saved yet. */
  readonly picked = new Map<string, string>();

  constructor(public view: View, readonly drafts: Drafts) {}

  get day(): Day {
    return this.view.days.find((d) => d.owner === this.owner) ?? this.view.days[0]!;
  }

  /** The day, where it is a town mix's: its name and its Delete are then the town mix's. */
  get town(): Day | null {
    return this.day.kind === "town_mix" ? this.day : null;
  }

  /** The one picked, or else the day's own. A day with none opens on a new mix, never on another day's. */
  get mix(): Mix {
    const id = this.picked.get(this.owner), held = this.day.active ?? this.day.running;
    const found = id === "" ? undefined : this.view.mixes.find((m) => m.mix === id) ?? this.view.mixes.find((m) => m.mix === held);
    return found ?? this.none;
  }

  /** A new mix as this day starts one. */
  private get none(): Mix {
    const parts = linesOf(this.view, this.day) as Mix["parts"];
    return parts.length > 0 ? { ...NONE, parts } : NONE;
  }

  /** A new one, or one that the day's list still offers (list/list.ts). */
  has(id: string): boolean {
    const { view, day } = this;
    return id === "" || view.mixes.some((m) => m.mix === id && (m.mix === (day.running ?? day.active) || m.mix === day.active || offers(view, day, m)));
  }

  /** A town mix that isn't made yet has something set and nobody on it: Save stands dimmed (SC72). */
  get nobody(): boolean {
    return this.day.owner === NEW_TOWN && this.day.person_ids.length === 0 && kept(this.draft.now).length > 0;
  }

  /** A new mix, not saved. */
  get unsaved(): boolean {
    return this.mix.mix === "";
  }

  /** A new mix that is still the day's own lines: there is nothing to save or to foretell until it is edited. */
  get untouched(): boolean {
    return this.unsaved && this.mix.parts.length > 0 && !edited(this.draft);
  }

  /** A new mix that started with the day's lines, which are its rows. */
  get seeded(): boolean {
    return this.unsaved && this.mix.parts.length > 0;
  }

  /** The town's work is what is open: nothing is set for this person, and no new mix is begun. */
  get onTown(): boolean {
    const { view, day } = this;
    return ofTown(view, day) && day.active === null && day.running === null && this.picked.get(this.owner) !== "" && !edited(this.draft);
  }

  /** Saving puts a mix to work only on a day that has none: nothing else would run. */
  private get goes(): boolean {
    return !this.view.mixes.some((m) => m.mix === this.day.active);
  }

  get draft(): Draft {
    const { mix, day } = this, kept = this.drafts.of(mix.mix, mix.parts);
    // a new mix begun on one day is not another's; the first one of all is anybody's
    const anothers = mix.mix === "" && this.view.mixes.length > 0 && kept.owner !== undefined && kept.owner !== day.owner;
    // the day's lines move with the town, and an untouched draft with them
    return anothers || mix.mix === "" && mix.parts.length > 0 && !edited(kept) ? fresh(mix.parts) : kept;
  }

  /** The jobs in it that are finished, or gone for good. */
  get finished(): Ref[] {
    return this.mix.parts.flatMap((p) => (p.kind === "card" && "finished" in p && p.finished ? [{ kind: p.kind, id: p.card }] : []));
  }

  /** The job of it that no longer counts, its heir being in. */
  get aside(): Ref | null {
    return asideOf(this.draft.now, this.mix.retired);
  }

  /** What "Add job" puts in: the heir of a job that is over comes with the share that one has as saved (903), any other as today. */
  joins(parts: readonly Part[], r: Ref): Part[] {
    const { retired } = this.mix, old: Ref | null = retired && r.kind === "card" && r.id === retired.heir.id ? { kind: "card", id: retired.id } : null;
    const had = old ? shareOf(this.mix.parts, old) : 0;
    return had > 0 ? past(parts, old, (rest) => withShare(rest, r, had)) : joined(parts, r);
  }

  /** The mix as edited still has the card that is gone, so it can't run. */
  get stopped(): boolean {
    const { retired } = this.mix;
    const now = this.draft.now;
    return retired !== null && (shareOf(now, { kind: "card", id: retired.id }) > 0 || now.some((p) => p.kind === "mix" && p.share > 0));
  }

  /** Who else has the mix, by their day, a rule of it or inside a mix of theirs, and the mixes that hold it. What is queued is the player's. */
  get users(): { people: string[]; mixes: string[]; ruled: boolean } {
    const { view, mix, day } = this;
    const has = (id: string | null): boolean => id !== null && holds(view.mixes, id, mix.mix);
    const ruled = (d: Day): boolean => d.rules.some((r) => r.kind === "mix" && r.mix === mix.mix);
    const named = (d: Day): (string | null)[] => [d.active, d.running, ...d.rules.map((r) => (r.kind === "mix" ? r.mix : null))];
    const queued = view.queued.map((row) => (row.kind === "mix" ? row.mix : null));
    const people = view.days.filter((d, i) => d.owner !== day.owner && [...named(d), ...(i === 0 ? queued : [])].some(has)).map((d) => inside({ id: d.owner, name: d.name }));
    const mixes = view.mixes.filter((m) => m.parts.some((p) => p.kind === "mix" && p.mix === mix.mix)).map((m) => m.name);
    return { people, mixes, ruled: view.days.some(ruled) };
  }

  /** Somebody else has the mix too, so a copy of it can be saved for this day alone (SC39). */
  get shared(): boolean {
    return !this.unsaved && this.users.people.length > 0;
  }

  /** What saving sends: the mix changes for everybody who has it (SC39). It puts no mix to work, but for the first of a day, and for
   * the `copy` of a shared mix, which is for this day alone. */
  saving(copy = false): Action[] {
    const { mix, draft } = this;
    if (this.unsaved) {
      // asked for, it is theirs to save as the editor filled it in
      return kept(draft.now).length > 0 && (!this.untouched || this.picked.get(this.owner) === "") ? this.savingAsNew(this.named) : [];
    }
    if (this.stopped || !edited(draft)) return [];
    const parts = kept(draft.now);
    if (this.shared && copy) return [{ kind: "save_own", owner: this.day.owner, shared: mix.mix, mix: freeId(this.view), name: null, parts }];
    return [{ kind: "save_mix", mix: mix.mix, name: null, parts }, ...this.work(mix.mix)];
  }

  /** What the forecast is asked: the mix, as edited or as saved, as if it were on. Nothing to try is the mix that is on, as saved.
   * `null`: there is no such thing to ask about. */
  trying(saved: boolean): Action[] | null {
    const { mix, draft, day } = this;
    if (this.stopped || this.unsaved && (saved || kept(draft.now).length === 0)) return null;
    if (day.owner === NEW_TOWN) return day.person_ids.length > 0 ? this.savingAsNew(null) : null;
    const id = this.unsaved ? freeId(this.view) : mix.mix;
    const save: Action[] = saved ? [] : [{ kind: "save_mix", mix: id, name: this.unsaved ? this.named : null, parts: kept(draft.now) }];
    return [...save, ...(day.running === id ? [] : [{ kind: "run_mix", owner: day.owner, mix: id } as const])];
  }

  /** The mix's name: the server's, which for a new mix that the player hasn't named is in what it foresaw. "": it isn't in yet. */
  nameIn(foreseen: Wire["Preview"] | null): string {
    if (!this.unsaved) return this.mix.name;
    const id = freeId(this.view);
    return this.named ?? foreseen?.mix_names.find((m) => m.mix === id)?.name ?? "";
  }

  /** What the sheet that asks about the mix says. `after`: what was foreseen of it. */
  asked(asking: Asking["kind"], after: Wire["Preview"] | null): Asking {
    const { people, mixes, ruled } = this.users;
    const town = this.town, first = firstTown(this.view);
    // a town mix that isn't made has nothing to delete, and no mix but its own to be saved as
    const made = this.day.owner !== NEW_TOWN;
    if (asking === "delete" && town) return { kind: "delete", mix: town.name, ruled: false, users: [], to: town.person_ids.length > 0 ? first!.name : undefined };
    if (asking === "delete") return { kind: "delete", mix: this.mix.name, ruled, users: [...people, ...mixes] };
    const parts = this.draft.now;
    const even = past(parts, this.aside, (rest) => evenly(rest, this.finished));
    return { kind: "more", town: town !== null, name: made ? town?.name ?? this.nameIn(after) : this.townName ?? "", users: people, evenly: !alike(parts, even), saveNew: made && !this.stopped && kept(parts).length > 0, drop: made && (town ? town !== first : !this.unsaved) };
  }

  private work(mix: string): Action[] {
    return this.goes ? [{ kind: "run_mix", owner: this.day.owner, mix }] : [];
  }

  /** `name`: what the player typed. Null: the game names it. */
  savingAsNew(name: string | null): Action[] {
    const mix = freeId(this.view), first = this.day.person_ids[0];
    if (this.day.owner === NEW_TOWN) return first === undefined ? [] : [{ kind: "new_town_mix", person_id: first, mix, name: this.townName, parts: kept(this.draft.now) }];
    return [{ kind: "save_mix", mix, name, parts: kept(this.draft.now) },
      ...this.work(mix)];
  }
}

/** The page's own id for a new mix, one that no mix has. */
export function freeId(view: View): string {
  let n = view.mixes.length + 1;
  while (view.mixes.some((m) => m.mix === `mix_${n}`)) n += 1;
  return `mix_${n}`;
}
