// The mix page (SC37 to SC43): one person's day, the cards in their mix, and what an edit does, on one phone screen.
import { el } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import type { Action } from "../shell/actions";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { wastedText } from "../work/facts";
import { Still } from "../work/press";
import { noAnswer, whyNot } from "../shell/refusal";
import { askSheet, type Asking } from "./ask";
import { dayBar } from "./bar";
import { stepped, undone, type Draft, type Drafts } from "./drafts";
import { Editing, type Shown } from "./editing";
import { effects } from "./effect";
import { dayName } from "./entry";
import { idleIn, nameOf } from "./facts";
import { Forecast } from "./forecast";
import { mixHead } from "./head";
import { queuePlan } from "../queue/plan";
import { offered, type Showing } from "./offered";
import { shareRows, type Row } from "./rows";
import { dragged, evenly, joined, kept, keyOf, nudged, refOf, shareOf, withShare, type Part, type Ref } from "./shares";
import { mixTools } from "./tools";
import { conflict } from "./twice";

/** With no more rows than this there is room for the stores' times. */
const FEW = 6;
/** A mix does several jobs at once: with fewer than this in it, what could be added is listed under them unasked. */
const SEVERAL = 2;

export class MixPage implements Screen {
  readonly node = el("main", "mix-page");
  private readonly title = el("h1", "heard-only");
  private readonly notice = el("p", "mix-notice");
  private readonly said = el("p", "refused");
  private readonly body = el("div", "mix-body");
  private readonly forecast: Forecast;
  private readonly head;
  private readonly bar;
  private readonly rows;
  private readonly tools;
  private readonly effect;
  private readonly plan;
  private readonly twice;
  private now: Editing | null = null;
  private owner = "";
  /** The mix to open on, until a view is there to open it. */
  private wanted: string | null = null;
  private chosen: Ref | null = null;
  /** What a new mix's save goes back to: whoever asked for it, or else the mix that was open. With neither, the page closes. */
  private made: ((mix: string) => void) | null = null;
  private from: string | null = null;
  private saving = false;
  private asking: Asking | null = null;
  /** What got no answer, to be asked again. */
  private retry: (() => void) | null = null;
  private readonly sheet;
  private readonly still: Still;

  constructor(private readonly ctx: ScreenContext, private readonly drafts: Drafts, private readonly close: () => void) {
    this.still = new Still(ctx.press, () => { this.redraw(); });
    this.forecast = new Forecast(ctx.actions, () => { this.redraw(); });
    this.head = mixHead(ctx, {
      back: close, person: (id) => { this.owner = id; if (this.now) { this.now.owner = id; this.restart(); } }, mix: (id) => { this.pick(id); },
      undo: () => { this.chosen = null; this.edit(undone); }, save: () => { if (this.retry) this.retry(); else void this.save(); },
    });
    this.bar = dayBar(ctx, (i, to, going) => { this.chosen = null; return this.edit((d) => stepped(d, dragged(d.now, i, to), going)); });
    this.rows = shareRows(ctx, {
      nudge: (r, way, going) => { this.share(r, (parts) => nudged(parts, r, way), going); },
      set: (r, share) => { this.share(r, (parts) => withShare(parts, r, share), false); },
      add: (r) => { this.join(r); },
    });
    this.tools = mixTools(ctx, { back: () => { this.look({ kind: "mix" }); }, add: () => { this.look({ kind: "add" }); },
      evenly: () => { this.chosen = null; this.edit((d) => stepped(d, evenly(d.now, this.now?.finished ?? []), false)); },
      rules: () => { ctx.goTo({ page: "rules", id: this.owner }); },
      saveNew: () => { this.ask({ kind: "name", given: this.now?.given ?? "" }); }, drop: () => { this.askDelete(); } });
    this.sheet = askSheet(ctx, { yes: (name) => { void (this.asking?.kind === "delete" ? this.drop(this.asking.mix) : this.saveAs(name)); }, no: () => { this.ask(null); } });
    this.effect = effects(ctx, (store) => {
      const on = this.now?.showing;
      this.look(on?.kind === "store" && on.store === store ? { kind: "mix" } : { kind: "store", store });
    });
    this.plan = queuePlan(ctx);
    this.twice = conflict(ctx, {
      take: () => { if (this.now) this.drafts.drop(this.now.mix.mix); this.restart(); },
      keep: () => { this.edit((d) => ({ ...d, from: this.now?.mix.parts ?? d.from })); },
    });
    this.said.setAttribute("role", "status");
    this.body.append(this.notice, this.twice.node, this.sheet.node, this.rows.node, this.tools.node, this.plan.node);
    this.node.append(this.title, this.head.node, this.bar.node, this.body, this.said, this.effect.node);
  }

  /** Opens on this person's day, on this mix where one is asked for: "" is a new one, and `made` is told what it was saved as. */
  show(owner: string, mix?: string, made?: (mix: string) => void): void {
    this.owner = owner;
    this.wanted = mix ?? null;
    this.made = made ?? null;
    this.from = null;
    if (this.now?.picked.get(owner) === "") this.now.picked.delete(owner);
    if (this.now) { this.now.owner = owner; this.restart(); }
  }

  /** From the head's list. */
  private pick(mix: string): void {
    if (!this.now) return;
    if (mix === "") { this.from = this.now.mix.mix; this.empty(); }
    this.now.picked.set(this.owner, mix);
    this.restart();
  }

  /** A new mix starts with nothing in it. The first one of all keeps what was left, as the way in says it does. */
  private empty(): void {
    if (this.now?.view.mixes.length) this.drafts.drop("");
  }

  draw(view: View): void {
    const news = this.now?.view.actions !== view.actions;
    this.now ??= new Editing(view, this.drafts, this.ctx.word("first_mix"));
    this.now.view = view;
    if (!view.days.some((d) => d.owner === this.owner)) this.owner = view.days[0]?.owner ?? "";
    this.now.owner = this.owner;
    const wanted = this.wanted;
    this.wanted = null;
    if (wanted !== null) this.now.picked.set(this.owner, wanted);
    if (wanted === "") this.empty();
    if (news || wanted !== null) this.foresee();
    this.redraw();
  }

  private foresee(): void {
    this.forecast.try(this.now?.trying() ?? []);
  }

  /** False: it changed nothing. */
  private edit(how: (d: Draft) => Draft): boolean {
    if (!this.now) return false;
    const was = this.now.draft, next = how(was);
    this.drafts.keep(this.now.mix.mix, next);
    this.quiet();
    this.foresee();
    this.redraw();
    return next !== was;
  }

  private join(r: Ref): void {
    if (!this.now) return;
    this.now.showing = { kind: "mix" };
    this.share(r, (parts) => joined(parts, r), false);
    this.rows.focus(r);
  }

  /** An edit of one job's share, which the bar then marks. */
  private share(r: Ref, how: (parts: readonly Part[]) => Part[], going: boolean): void {
    this.chosen = r;
    this.edit((d) => stepped(d, how(d.now), going));
  }

  private restart(): void {
    this.chosen = null;
    this.quiet();
    if (this.now) this.now.showing = { kind: "mix" };
    this.foresee();
    this.redraw();
  }

  private look(next: Showing): void {
    if (!this.now) return;
    this.now.showing = next;
    this.redraw();
    this.body.scrollTop = 0;
    this.rows.focus(null);
  }

  /** Forgets what was asked and what came of it. */
  private quiet(): void {
    this.said.textContent = "";
    this.asking = null;
    this.retry = null;
  }

  private ask(asking: Asking | null): void {
    this.quiet();
    this.asking = asking;
    this.redraw();
    if (!asking) this.rows.focus(null);
  }

  private askDelete(): void {
    if (!this.now) return;
    const { people, mixes, ruled } = this.now.users;
    this.ask({ kind: "delete", mix: this.now.mix.mix, ruled, users: [...people, ...mixes] });
  }

  private async save(): Promise<void> {
    if (!this.now) return;
    const { unsaved } = this.now, from = this.now.mix.mix, doing = this.now.trying(), { owner } = this;
    await this.send(doing, from, () => { if (unsaved) this.back(doing); else this.now?.picked.delete(owner); }, () => this.save());
  }

  private async saveAs(name: string): Promise<void> {
    if (!this.now) return;
    const { unsaved } = this.now, from = this.now.mix.mix, doing = this.now.tryingAsNew(name), { owner } = this;
    await this.send(doing, from, () => {
      this.asking = null;
      if (unsaved) this.back(doing);
      else this.now?.picked.set(owner, savedAs(doing));
    }, () => this.saveAs(name));
  }

  private back(saved: readonly Action[]): void {
    this.now?.picked.delete(this.owner);
    const { made, from } = this;
    this.from = null;
    if (from !== null) this.now?.picked.set(this.owner, from);
    if (made) { this.close(); made(savedAs(saved)); }
    else if (from === null) this.close();
  }

  private async drop(mix: string): Promise<void> {
    await this.send([{ kind: "delete_mix", mix }], mix, () => { this.now?.picked.forEach((id, o) => { if (id === mix) this.now?.picked.delete(o); }); this.asking = null; }, () => this.drop(mix));
  }

  /** One request after another, and `done` once all are in; `from` is the mix whose draft that settles. */
  private async send(doing: Action[], from: string, done: () => void, again: () => Promise<void>): Promise<void> {
    if (this.saving) return;
    this.saving = true;
    this.retry = null;
    this.said.textContent = "";
    this.redraw();
    try {
      for (const action of doing) {
        const got = await this.ctx.actions.act(action);
        if (got) {
          if (got.why === "stale" && !got.view) await this.ctx.actions.open();   // refused against this very count: what is on screen is old
          this.said.textContent = whyNot(this.ctx, got);
          return;
        }
        if (action.kind === "save_mix" || action.kind === "delete_mix") this.drafts.drop(from);
      }
      done();
    } catch {
      this.retry = () => { void again(); };
    } finally {
      this.saving = false;
      this.foresee();
      this.redraw();
      if (!this.said.hidden) this.said.scrollIntoView?.({ block: "center" });   // large text: the page scrolls, and the line is below
    }
  }

  private redraw(): void {
    const { now, ctx } = this;
    if (!now) return;
    const { view, mix, day, draft } = now;
    const { after } = this.forecast;
    const tiles = now.tiles(after);
    const key = this.chosen && keyOf(this.chosen);
    const mine = day.owner === view.days[0]?.owner;
    const elsewhere = this.drafts.elsewhere(mix.mix, mix.parts);
    this.title.textContent = mine ? ctx.word("your_day") : dayName(ctx, day);
    this.head.draw({
      people: view.days.map((d) => ({ id: d.owner, text: d.name })), owner: day.owner, mixes: this.mixes(now), mix: mix.mix, saving: this.saving,
      undo: draft.steps.length > 0, save: this.retry !== null || now.trying().length > 0 && kept(draft.now).length > 0 && !elsewhere,
    });
    const bar = mine ? after?.bar ?? view.bar : null;
    const idle = idleIn(view, now.runs(after) ? bar : null, draft.now);
    this.bar.draw({ view, bar, parts: draft.now, chosen: key, idle });
    const food = this.still.say(new Map([[day.owner, day.doing ?? ""]])).get(day.owner)!;
    this.notice.textContent = now.stopped && mix.retired ? ctx.word("retired_mix", { card: mix.retired.name }) : food;
    this.notice.hidden = this.notice.textContent === "";
    this.notice.classList.toggle("getting-food", !now.stopped);
    this.node.classList.toggle("cannot-run", now.stopped);
    this.node.classList.toggle("roomy", tiles.length <= FEW);
    this.twice.draw(elsewhere ? { saved: mix.parts, mine: draft.now } : null);
    const label = this.label(now, tiles.length > 0);
    const full = tiles.map((t) => this.wasted(t));
    const was = draft.steps.at(-1);
    const rows = tiles.map((t, i): Row => ({ ...t, empty: t.order !== null && idle.empty[t.order]!, full: full[i] ?? null, gave: this.chosen && was && keyOf(t.ref) !== key ? Math.max(0, shareOf(was, t.ref) - t.share) : 0 }));
    const own = now.showing.kind === "mix";
    const offers = own && kept(draft.now).length < SEVERAL ? this.offers(now) : [];
    this.rows.draw(rows, offers, own ? idle.idle : null, label);
    this.tools.draw(now, label, offers.length > 0);
    this.plan.draw(view);
    const limit = now.showing.kind === "store" ? now.showing.store : null;
    this.effect.draw({ view, after, waiting: this.forecast.waiting, full: full.filter((f) => f !== null), limit });
    if (this.forecast.refused) this.said.textContent = whyNot(ctx, this.forecast.refused);
    const asked = this.asking, unanswered = this.retry !== null;
    this.sheet.draw(asked, mix.name, unanswered, asked ? this.said.textContent : "");
    this.rows.node.hidden = this.tools.node.hidden = asked !== null;
    if (unanswered && !asked) noAnswer(ctx, this.said, this.head.save);
    this.said.hidden = asked !== null || this.said.textContent === "";
  }

  private offers({ view, mix, draft }: Editing): Row[] {
    return offered(view, mix, draft.now).map((ref) => ({ ref, name: nameOf(view, mix, ref), share: 0, order: null, full: null, gone: false, finished: false, empty: false, gave: 0 }));
  }

  private wasted({ waste }: Shown): string | null {
    if (!waste) return null;
    return `${this.ctx.word("store_full", { item: waste.name })}, ${wastedText(this.ctx, waste)}`;
  }

  /** What the tiles are. */
  private label({ view, showing, mix }: Editing, some: boolean): string {
    if (showing.kind === "mix") return mix.name;
    if (showing.kind === "add") return this.ctx.word("add");
    const store = view.stores.find((s) => s.store === showing.store)?.name ?? "";
    return this.ctx.word(some ? "makes" : "makes_none", { store });
  }

  /** Each mix by its name, and what sets it apart: that it can't run, isn't saved, or runs now by a rule. The new one is last. */
  private mixes(now: Editing): { id: string; text: string }[] {
    const { view, day } = now;
    const { ctx } = this;
    const says = (m: Wire["Mix"]): string[] => [
      m.name, ...(m.retired ? [ctx.word("retired")] : []), ...(this.drafts.has(m.mix) ? [ctx.word("draft")] : []),
      ...(m.mix === day.running && day.running !== day.active ? [ctx.word("now")] : [])];
    const added = now.unsaved && view.mixes.length > 0 && now.given || ctx.word("new_mix");
    return [...view.mixes.map((m) => ({ id: m.mix, text: says(m).join(" \u00b7 ") })), { id: "", text: added }];
  }
}

const savedAs = (doing: readonly Action[]): string => doing.flatMap((a) => (a.kind === "save_mix" ? [a.mix] : []))[0]!;
