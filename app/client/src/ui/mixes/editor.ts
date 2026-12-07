// The mix editor (docs/design/opening-screen/mixes.md, "The mix editor"): a name, Save, the split bar, then what the edit
// does: live totals (editortotals.ts) and the goals it moves (goaltimes.ts); one row per entry with what it does at its
// share and a Remove; the cards that can join, folded behind one "+ Add"; Save as new and Delete at the foot. Save commits
// and never changes which mix runs (game/mixes/mix.ts); ✕ closes, keeping unsaved edits as a draft (editordrafts.ts).
// A card joins with a real share (an equal slice from the others) and leaves by Remove or by being dragged off the bar.
// The "after" numbers are the engine's own: the edit is sent as a dry run (Actions.dryRun) and its view read, never
// kept, so the page computes no rate; an edit still holding a retired or completed card is previewed without it, as
// Save will need it gone. Rates are facts: nothing here says balanced, efficient or better.
import type { Condition, Decision, Mix, View } from "../../api/types";
import { dropComponent, holdsCard, holdsGoneCard, joinCard, mixesFull, runningMix, saveDecisions, withoutGone, withShares } from "../../game/mixes/mix";
import { freeName, repointRule } from "../../game/rules/orders";
import { queueFull, queueStint } from "../../game/mixes/queue";
import { UI } from "../../game/page/text";
import { el, setText, tapFeedback } from "../dom";
import type { NewMarks } from "../../game/lessons/marks";
import { segmentSpecs } from "../hands/hands";
import type { PartContext } from "../part";
import { deleteParts } from "./editordelete";
import { Drafts, taskName } from "./editordrafts";
import { AddFold } from "./editoradds";
import { entryRows } from "./editorrows";
import { afterHead, totalsRows } from "./editortotals";
import { goalRows } from "./goaltimes";
import { storeRows } from "./storetimes";
import { MixPreview } from "./mixpreview";
import { ShareBar } from "./sharebar";
import { stintParts } from "../next/stint";


export class MixEditor {
  readonly root = el("section", "editor");
  private readonly nameInput = el("input", "editor-name");
  private readonly save = el("button", "primary");
  private readonly saveNew = el("button", "quiet");
  /** Why Save refuses the name typed: one the game keeps, or another saved mix's. */
  private readonly refuse = el("p", "editor-refuse");
  private readonly bar: ShareBar;
  private readonly entries = el("div", "editor-entries");
  private readonly totals = el("div", "editor-totals");
  private readonly adds: AddFold;
  private readonly danger = el("div", "editor-delete");
  private readonly stint = el("div", "editor-stint");
  private picking = false;
  private view: View | null = null;
  private after: View | null = null;
  private from: string | null = null;
  /** A new mix made for this rule (a rule slot's picker in the Rules tab): saving points the rule at it. */
  private forRule: number | null = null;
  private local: Mix | null = null;
  private asking = false;
  /** The player has typed a name: the one the tasks would give is no longer written over it. */
  private named = true;
  private readonly drafts = new Drafts();
  private readonly preview = new MixPreview(
    () => this.previewDecisions(), (ds) => this.ctx.actions.dryRun(ds), (after) => this.previewed(after),
  );

  constructor(
    private readonly ctx: PartContext, private readonly closed: () => void, private readonly marks: NewMarks,
  ) {
    const { catalog } = ctx;
    const { text } = catalog;
    this.root.hidden = true;
    this.bar = new ShareBar("large", catalog.content.scales.bp, (bp) => catalog.format.share(bp), {
      moving: (shares, d) => {
        this.setShares(shares);
        this.ctx.actions.highlight(d < 0 ? null : this.local?.components.slice(d, d + 2).flatMap((c) => (c.kind === "card_share" ? [c.card] : [])) ?? null);
      },
      commit: (shares) => { this.ctx.actions.highlight(null); this.setShares(shares); },
      remove: (i) => this.drop(i),
    });
    this.adds = new AddFold(catalog, this.marks, () => this.bar.root, (card) => this.join(card));
    const label = el("label", "editor-label");
    const pencil = el("span", "editor-name-mark", "✎");
    pencil.setAttribute("aria-hidden", "true");
    label.append(el("span", "", text.get(UI.name)), this.nameInput, pencil);
    Object.assign(this.nameInput, { maxLength: 40, placeholder: text.get(UI.newMix) });
    this.nameInput.addEventListener("input", () => { this.named = true; this.drawButtons(); this.preview.schedule(); });
    for (const [b, key] of [[this.save, UI.save], [this.saveNew, UI.saveNew]] as const) {
      b.type = "button";
      setText(b, text.get(key));
    }
    this.save.addEventListener("click", () => this.commit(false));
    this.saveNew.addEventListener("click", () => this.commit(true));
    const close = el("button", "editor-close", "✕");   // leaves the edit as a draft; the rows' Remove takes a task out
    close.type = "button";
    close.setAttribute("aria-label", text.get(UI.close));
    close.addEventListener("click", () => this.close());
    const head = el("div", "editor-head");
    const buttons = el("div", "editor-buttons");
    buttons.append(this.save, close);
    head.append(label, buttons, this.refuse);
    const foot = el("div", "editor-foot"); foot.append(this.saveNew, this.danger);   // Save as new, then Delete
    this.root.append(head, this.bar.root, this.totals, this.stint, this.entries, this.adds.root, foot);   // the results sit under the bar, so a drag shows its effect in view
  }

  get open(): boolean {
    return !this.root.hidden;
  }

  /** Opens on a saved mix (the running one when null). */
  show(view: View, mixId: string | null): void {
    const mix = (mixId ? view.mixes.find((m) => m.id === mixId) : runningMix(view)) ?? null;
    if (mix) this.openOn(view, mix, mix.id, null);
  }

  /** Opens on a mix with no cards; Save waits for a card. The first mix is named as the game names it; a later one takes its
   * name from its tasks until the player names it. With `forRule`, saving points that rule at the new mix instead of running it. */
  showNew(view: View, forRule: number | null = null): void {
    const first = view.mixes.length === 0;
    this.openOn(view, { id: first ? freeName(view, this.ctx.catalog.text.get(UI.defaultMix)) : "", components: [] }, null, forRule);
    this.named = first;
  }

  private openOn(view: View, mix: Mix, from: string | null, forRule: number | null): void {
    this.view = view;
    this.from = from;
    this.forRule = forRule;
    this.preview.reset();
    this.local = structuredClone(from === null ? mix : this.drafts.restore(mix));
    this.nameInput.value = this.local.id;
    this.named = true;
    this.asking = this.picking = false;
    this.adds.reset();
    this.after = view;
    this.root.hidden = false;
    this.draw();
    this.preview.schedule();
  }

  /** Leaves the editor. A saved mix with unsaved edits keeps them as a draft (reopening Edit restores it); Save and Delete
   * drop the draft first (`discard`). */
  close(): void {
    const { local, from } = this;
    if (local && from !== null) this.drafts.keep(from, { ...local, id: this.nameInput.value.trim() || local.id }, this.view?.mixes.find((m) => m.id === from));
    this.root.hidden = true;
    this.preview.reset();
    this.local = null;
    this.ctx.actions.highlight(null);
    this.closed();
  }

  /** Drops the draft and the edit with it, so the close that follows keeps nothing. */
  private discard(): void {
    if (this.from !== null) this.drafts.drop(this.from);
    this.local = null;
  }

  /** A new view while open: the "now" column and the cards that can join follow it; the edit stays as it is. */
  update(view: View): void {
    this.view = view;
    if (!this.open || !this.local) return;
    if (this.from !== null && !view.mixes.some((m) => m.id === this.from)) { this.discard(); this.close(); return; }   // deleted
    this.draw();
    this.preview.schedule();   // the after must be of this view's instant (contract/wire/endpoints.txt, dry-run), not the last one's
  }

  private setShares(shares: number[]): void {
    if (!this.local) return;
    this.local = withShares(this.local, shares);
    this.drawEntries();
    this.preview.schedule();
  }

  private join(card: string): void {
    if (!this.local || holdsCard(this.local, card)) return;
    this.marks.clear(card);
    tapFeedback();
    this.local = joinCard(this.local, card, this.ctx.catalog.content.scales.bp);
    this.nameFromTasks();
    this.draw();
    this.preview.schedule();
  }

  private drop(i: number): void {
    if (!this.local || this.local.components.length < 2) return;
    tapFeedback();
    this.local = dropComponent(this.local, i, this.ctx.catalog.content.scales.bp);
    this.nameFromTasks();
    this.draw();
    this.preview.schedule();
  }

  /** While the player has not named a new mix, its name is its tasks, in order ("Forage + Cut wood"), made free of the saved mixes' names. */
  private nameFromTasks(): void {
    const { local, view } = this;
    if (this.named || !local || !view) return;
    this.nameInput.value = taskName(view, segmentSpecs(this.ctx, local, view).map((s) => s.label), this.nameInput.maxLength);
  }

  private edited(): Mix | null {
    const name = this.nameInput.value.trim();
    return this.local && name ? { ...this.local, id: name } : null;
  }

  /** The edit holds a card no longer in play (retired or completed): it must leave before the mix can run again. */
  private holdsGone(): boolean {
    return !!this.local && !!this.view && holdsGoneCard(this.local, this.view);
  }

  private commit(asNew: boolean): void {
    const view = this.view;
    const mix = this.edited();
    if (!view || !mix || mix.components.length === 0 || this.holdsGone()) return;
    tapFeedback();
    const decisions = this.forRule !== null && this.from === null
      ? [{ kind: "save_mix" as const, mix }, repointRule(view, this.forRule, mix.id)]
      : saveDecisions(view, mix, this.from, asNew);
    for (const d of decisions) this.ctx.actions.decide(d);
    this.discard();
    this.close();
  }

  /** Saves the edit when it differs from the saved mix, then queues it until `until` (contract/goals/goal-stints.txt, "Goal stints"). */
  private runUntil(until: Condition): void {
    const view = this.view;
    const mix = this.edited();
    if (!view || !mix || this.save.disabled) return;
    tapFeedback();
    const saved = view.mixes.find((m) => m.id === mix.id);
    const decisions = saved && JSON.stringify(saved) === JSON.stringify(mix) ? [] : saveDecisions(view, mix, this.from, false);
    for (const d of [...decisions, queueStint(view, mix.id, until)]) this.ctx.actions.decide(d);
    this.discard();
    this.close();
  }

  /** The edit as a dry run is sent, null when there is nothing to preview. */
  private previewDecisions(): Decision[] | null {
    const view = this.view;
    const edited = this.edited();
    const mix = edited && view ? withoutGone(edited, view, this.ctx.catalog.content.scales.bp) : null;
    if (!view || !mix || mix.components.length === 0 || !this.open) return null;
    const runs = mix.id === view.running_mix_id || mix.id === view.active_mix_id;   // the same rule as saveDecisions' switch
    return runs ? [{ kind: "save_mix", mix }] : [{ kind: "save_mix", mix }, { kind: "switch_mix", mix_id: mix.id }];
  }

  private previewed(after: View | null): void {
    if (!this.open) return;
    this.after = after;
    this.drawEntries();
    this.drawTotals();
  }

  private draw(): void {
    const mix = this.local;
    if (!mix || !this.view) return;
    this.bar.set(segmentSpecs(this.ctx, mix, this.view), mix.components.map((c) => c.share_bp));
    this.drawEntries();
    this.drawTotals();
    this.adds.draw(this.view, mix);
    this.drawButtons();
    this.drawDelete();
  }

  /** Save and Save as new as the edit allows. A name beginning as the game's mixes do is refused, and so is another
   * saved mix's name, which Save would overwrite; the line under the name says which. */
  private drawButtons(): void {
    const view = this.view;
    const { text, content } = this.ctx.catalog;
    const name = this.nameInput.value.trim();
    const taken = !!view && view.mixes.some((m) => m.id === name);
    const reserved = name.startsWith(content.limits.reserved_mix_prefix);
    const other = taken && name !== this.from;
    const empty = (this.local?.components.length ?? 0) === 0;
    const full = !!view && mixesFull(this.ctx.catalog, view);
    this.save.disabled = !name || empty || this.holdsGone() || reserved || other || (full && !taken);
    this.saveNew.hidden = this.from === null;
    this.saveNew.disabled = !name || empty || this.holdsGone() || reserved || taken || full;
    this.refuse.hidden = !reserved && !other;
    this.refuse.textContent = reserved ? text.fill(UI.mixNameReserved, { prefix: content.limits.reserved_mix_prefix })
      : other ? text.get(UI.mixNameTaken) : "";
  }

  private drawEntries(): void {
    const mix = this.local;
    const view = this.view;
    if (!mix || !view) return;
    this.entries.replaceChildren(...entryRows(this.ctx, mix, view, this.after, (i) => this.drop(i)));
  }

  private drawTotals(): void {
    const { view, after, from } = this;
    if (!view) return;
    const { catalog } = this.ctx;
    const unknown = this.preview.unknown ? [el("p", "totals-unknown", catalog.text.get(UI.forecastUnknown))] : [];
    const second = afterHead(catalog, view, from);
    this.totals.replaceChildren(...unknown, ...totalsRows(catalog, view, after, from), ...goalRows(catalog, view, after, second),
      ...storeRows(catalog, view, after, second));
    const off = this.save.disabled || queueFull(catalog, view);
    this.stint.hidden = this.forRule !== null;
    this.stint.replaceChildren(...stintParts(catalog, after, this.picking, off, () => { this.picking = !this.picking; this.drawTotals(); }, (r) => this.runUntil(r)));
  }

  /** Delete asks once, in place (editordelete.ts). */
  private drawDelete(): void {
    const { view, from } = this;
    const ask = (on: boolean): void => { this.asking = on; this.drawDelete(); };
    this.danger.replaceChildren(...(view && from !== null ? deleteParts(this.ctx, view, from, this.asking, ask, () => { this.discard(); this.close(); }) : []));
  }
}
