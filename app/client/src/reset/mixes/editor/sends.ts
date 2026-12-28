// The editor's requests: saving, naming and deleting a mix, one request after another, and where the page goes once they are in.
import { firstTown, madeFor, withNew } from "./town";
import { el } from "../../../ui/dom";
import type { Action } from "../../shell/actions";
import { whyNot } from "../../shell/refusal";
import type { ScreenContext, View } from "../../shell/screen";
import type { Drafts } from "../drafts";
import type { Editing } from "../editing";
import { alike, shareOf } from "../shares";
import type { Asking } from "./ask";

/** A request, or one that can be written only once those before it are in. */
type Step = Action | (() => Action);

export abstract class MixSends {
  protected now: Editing | null = null;
  protected owner = "";
  /** What a new mix's save goes back to: whoever asked for it, or else the mix that was open. With neither, the page closes. */
  protected made: ((mix: string) => void) | null = null;
  protected from: string | null = null;
  protected saving = false;
  protected asking: Asking["kind"] | null = null;
  /** What got no answer, to be asked again. */
  protected retry: (() => void) | null = null;
  /** The request of those that `retry` asks again first. */
  protected unanswered: Action | null = null;
  protected readonly said = el("p", "refused");
  /** The step for a stopped mix that the editor is on (SC43). */
  protected readonly step = el("p", "stop-lesson");
  protected readonly notice = el("p", "mix-notice");

  constructor(protected readonly ctx: ScreenContext, protected readonly drafts: Drafts, protected readonly close: () => void) {}

  protected abstract foresee(): void;
  protected abstract redraw(): void;

  /** Over the rows: the next step while the player has never dealt with a stopped mix, then why this one has stopped. */
  protected tell({ view, mix, draft, stopped }: Editing): void {
    const gone = view.stop_lesson ? mix.retired : null;
    const swapped = gone && shareOf(draft.now, { kind: "card", id: gone.id }) === 0 && shareOf(draft.now, { kind: "card", id: gone.heir.id }) > 0;
    this.step.textContent = gone ? this.ctx.word(swapped ? "stopped_save" : "stopped_add", { card: gone.name, new: gone.heir.name }) : "";
    this.step.hidden = !gone;
    this.notice.textContent = stopped && mix.retired ? this.ctx.word("retired_heir", { card: mix.retired.name, new: mix.retired.heir.name }) : "";
    this.notice.hidden = this.notice.textContent === "";
  }

  protected async save(copy = false): Promise<void> {
    if (!this.now) return;
    const { unsaved, day } = this.now, from = this.now.mix.mix, doing: Step[] = this.now.saving(copy), { owner } = this;
    if (madeFor(owner) !== null && doing.length > 0) doing.push(...this.others(day.person_ids));
    await this.send(doing, from, () => {
      if (unsaved) this.back(doing);
      else if (typeof doing[0] !== "function" && doing[0]?.kind === "save_own") this.now?.picked.set(owner, doing[0].mix);
    });
  }

  /** A new town mix is made with the first; the rest follow in one move to it, whose id only the view after that has. */
  private others([first, ...rest]: readonly string[]): Step[] {
    if (rest.length === 0) return [];
    return [() => {
      const town = this.ctx.actions.view!.people.find((p) => p.person === first)!.in_group!.owner;
      this.owner = this.now!.owner = town;   // it stands with the first on it, whatever comes of this: the page is its own from here
      return { kind: "place_people", person_ids: rest, goes_to: town };
    }];
  }

  /** A name is kept at once, with the mix as saved: what isn't saved stays a draft. */
  protected async rename(name: string): Promise<void> {
    const town = this.now?.town;
    if (town && madeFor(town.owner) !== null) {
      this.now!.townName = name || null;
      this.now!.view = withNew(this.now!.view, town.owner, name || this.ctx.word("new_town_mix"), this.now!.townPeople);
      this.redraw();
      return;
    }
    if (town) {
      if (name !== town.name) await this.send([{ kind: "name_town_mix", town_mix: town.owner, name: name || null }], null, () => {});
      return;
    }
    if (!this.now || name === (this.now.named ?? this.now.mix.name)) return;
    const { mix, unsaved } = this.now;
    if (unsaved) { this.now.named = name; this.redraw(); return; }
    await this.send([{ kind: "save_mix", mix: mix.mix, name, parts: mix.parts }], null, () => {});
  }

  /** Of the town mix that isn't made yet. */
  protected pickPeople(people: string[]): void {
    const now = this.now!;
    now.townPeople = people;
    now.view = withNew(now.view, this.owner, now.townName ?? this.ctx.word("new_town_mix"), people);
    this.foresee();
    this.redraw();
  }

  /** `name`: what the player typed for the copy, or "". */
  protected async saveAs(name: string): Promise<void> {
    if (!this.now) return;
    const { unsaved, mix } = this.now, from = mix.mix, { owner } = this;
    const doing = this.now.savingAsNew(name || (unsaved ? this.now.named : null));
    await this.send(doing, from, () => {
      this.asking = null;
      if (unsaved) this.back(doing);
      else this.now?.picked.set(owner, savedAs(doing));
    });
  }

  private back(saved: readonly Step[]): void {
    this.now?.picked.delete(this.owner);
    const { made, from } = this, mix = savedAs(saved);
    this.from = null;
    // what was changed while it was on its way is left to save: the editor stays on it, unless it was asked for elsewhere
    const stays = !made && this.drafts.has(mix) && madeFor(this.owner) === null, on = stays ? mix : from;
    if (on !== null) this.now?.picked.set(this.owner, on);
    if (made) { this.close(); made(mix); }
    else if (on === null) this.close();
  }

  protected async drop(mix: string): Promise<void> {
    await this.send([{ kind: "delete_mix", mix }], mix, () => { this.now?.picked.forEach((id, o) => { if (id === mix) this.now?.picked.delete(o); }); this.asking = null; });
  }

  /** Yes to the sheet's Delete: the town mix whose page it is, or else the mix. */
  protected async dropAsked(): Promise<void> {
    if (!this.now) return;
    const town = this.now.town?.owner;
    if (town === undefined) return this.drop(this.now.mix.mix);
    const first = firstTown(this.now.view)!.owner;
    await this.send([{ kind: "delete_town_mix", town_mix: town }], null, () => { this.asking = null; this.owner = first; if (this.now) this.now.owner = first; });
  }

  /** One request after another, and `done` once all are in; `from` is the mix whose draft is sent. */
  protected async send(doing: Step[], from: string | null, done: () => void): Promise<void> {
    if (this.saving) return;
    this.saving = true;
    this.retry = null;
    this.said.textContent = "";
    this.redraw();
    let at = 0;
    try {
      for (; at < doing.length; at++) {
        const step = doing[at]!, action = typeof step === "function" ? step() : step;
        doing[at] = action;
        if (from !== null && (action.kind === "save_mix" || action.kind === "save_own" || action.kind === "new_town_mix")) this.drafts.sending(from, action);
        const got = await this.ctx.actions.act(action);
        if (got) {
          if (got.why === "stale" && !got.view) await this.ctx.actions.open();   // refused against this very count: what is on screen is old
          this.said.textContent = whyNot(this.ctx, got);
          return;
        }
        if (from !== null && action.kind === "delete_mix") this.drafts.drop(from);
        else this.drafts.landed(this.ctx.actions.view!.mixes);
      }
      done();
    } catch {
      // the same requests again, from the one that got no answer: the server does none of them twice
      this.unanswered = doing[at] as Action;
      this.retry = () => { void this.send(doing.slice(at), from, done); };
    } finally {
      this.saving = false;
      this.foresee();
      this.redraw();
    }
  }
}

/** The view has what this request saves, so it was done and only its answer was lost. */
export function inView(mixes: View["mixes"], action: Action): boolean {
  if (action.kind !== "save_mix" && action.kind !== "save_own" && action.kind !== "new_town_mix") return false;
  const saved = mixes.find((m) => m.mix === action.mix);
  // the name sent with a new town mix is the town mix's, not the mix's
  return saved !== undefined && alike(saved.parts, action.parts) && (action.kind === "new_town_mix" || action.name === null || saved.name === action.name);
}

const savedAs = (doing: readonly Step[]): string => doing.flatMap((a) => (typeof a !== "function" && (a.kind === "save_mix" || a.kind === "new_town_mix") ? [a.mix] : []))[0]!;
