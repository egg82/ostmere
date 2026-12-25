// The mix editor (SC37 to SC43): one person's day, the jobs of one mix with one of them open, and what an edit does.
import { el } from "../../ui/dom";
import type { Action } from "../shell/actions";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { Still } from "../work/press";
import { noAnswer, whyNot } from "../shell/refusal";
import { queuePlan } from "../queue/plan";
import { addTiles } from "./add";
import { goalLine } from "./after";
import { askSheet, type Asking } from "./ask";
import { dayBar } from "./bar";
import { stepped, undone, type Draft, type Drafts } from "./drafts";
import { Editing } from "./editing";
import { dayName } from "./entry";
import { idleIn, nameOf } from "./facts";
import { mixFoot } from "./foot";
import { Forecast } from "./forecast";
import { mixHead } from "./head";
import { makersOf, offered } from "./offered";
import { shareRows } from "./rows";
import { dragged, evenly, joined, kept, keyOf, nudged, refOf, shareOf, withShare, alike, type Part, type Ref } from "./shares";
import { shown, stateOf } from "./shown";
import { conflict } from "./twice";
import { rulesOpen } from "./rules/ruleset";

export class MixPage implements Screen {
  readonly node = el("main", "mix-page");
  private readonly title = el("h1", "heard-only");
  private readonly notice = el("p", "mix-notice");
  private readonly said = el("p", "refused");
  private readonly body = el("div", "mix-body");
  private readonly under = el("div", "mt-under");
  private readonly more = el("button", "quiet-button mt-stores");
  private readonly forecast: Forecast;
  /** The mix as saved, asked for only where today's view doesn't say it. */
  private readonly saved: Forecast;
  private readonly head;
  private readonly bar;
  private readonly goal;
  private readonly rows;
  private readonly tiles;
  private readonly foot;
  private readonly plan;
  private readonly twice;
  private now: Editing | null = null;
  private owner = "";
  /** The mix to open on, until a view is there to open it. */
  private wanted: string | null = null;
  private adding = false;
  /** The store whose makers the tiles show, in place of all that could be added. */
  private short: string | null = null;
  private allStores = false;
  /** What a new mix's save goes back to: whoever asked for it, or else the mix that was open. With neither, the page closes. */
  private made: ((mix: string) => void) | null = null;
  private from: string | null = null;
  private saving = false;
  private asking: Asking["kind"] | null = null;
  /** What got no answer, to be asked again. */
  private retry: (() => void) | null = null;
  private readonly sheet;
  private readonly still: Still;

  constructor(private readonly ctx: ScreenContext, private readonly drafts: Drafts, private readonly close: () => void) {
    this.still = new Still(ctx.press, () => { this.redraw(); });
    this.forecast = new Forecast(ctx.actions, () => { this.redraw(); });
    this.saved = new Forecast(ctx.actions, () => { this.redraw(); });
    this.head = mixHead(ctx, drafts, {
      back: close, person: (id) => { this.owner = id; if (this.now) { this.now.owner = id; this.restart(); } },
      mix: (owner, id) => { this.owner = owner; if (this.now) this.now.owner = owner; this.pick(id); },
    });
    this.bar = dayBar(ctx, (i, to, going) => {
      const part = this.now?.draft.now[i];
      if (part) this.tune(refOf(part));
      return this.edit((d) => stepped(d, dragged(d.now, i, to), going));
    });
    this.goal = goalLine(ctx, (store) => { this.short = this.short === store ? null : store; this.adding = false; this.redraw(); });
    this.rows = shareRows(ctx, {
      open: (r) => { this.tune(r); this.redraw(); this.rows.focus(r); },
      nudge: (r, way, going) => { this.share(r, (parts) => nudged(parts, r, way), going); },
      set: (r, share) => { this.share(r, (parts) => withShare(parts, r, share), false); },
    });
    this.tiles = addTiles(ctx, (r) => {
      // a maker that the mix has already is only opened
      if (this.short !== null && this.now && shareOf(this.now.draft.now, r) > 0) { this.short = null; this.tune(r); this.redraw(); this.rows.focus(r); return; }
      this.share(r, (parts) => joined(parts, r), false);
    });
    this.foot = mixFoot(ctx, {
      rules: () => { ctx.goTo({ page: "rules", id: this.owner }); }, more: () => { this.ask("more"); },
      add: () => { this.adding = !this.adding; this.short = null; this.redraw(); },
      undo: () => { this.edit(undone); }, save: () => { if (this.retry) this.retry(); else void this.save(); },
    });
    this.sheet = askSheet(ctx, {
      rename: (name) => { void this.rename(name); }, saveNew: (name) => { void this.saveAs(name); }, drop: () => { this.ask("delete"); },
      evenly: () => { this.ask(null); this.edit((d) => stepped(d, evenly(d.now, this.now?.finished ?? []), false)); },
      yes: () => { if (this.now) void this.drop(this.now.mix.mix); }, no: () => { this.ask(null); this.foot.more.focus(); },
    });
    this.plan = queuePlan(ctx);
    this.twice = conflict(ctx, {
      take: () => { if (this.now) this.drafts.drop(this.now.mix.mix); this.restart(); },
      keep: () => { this.edit((d) => ({ ...d, from: this.now?.mix.parts ?? d.from })); },
    });
    this.said.setAttribute("role", "status");
    this.more.type = "button";
    this.more.addEventListener("click", () => { this.allStores = !this.allStores; this.redraw(); });
    this.body.append(this.notice, this.twice.node, this.rows.node, this.more, this.plan.node);
    this.under.append(this.said, this.tiles.node, this.foot.node);
    this.node.append(this.title, this.head.node, this.bar.node, this.goal.node, this.body, this.under, this.sheet.node);
  }

  /** Opens on this person's day, on this mix where one is asked for: "" is a new one, and `made` is told what it was saved as. */
  show(owner: string, mix?: string, made?: (mix: string) => void): void {
    this.owner = owner;
    this.wanted = mix ?? null;
    this.made = made ?? null;
    this.from = null;
    this.adding = mix === "";
    this.now?.picked.delete(owner);
    if (this.now) { this.now.owner = owner; this.restart(); }
  }

  /** From the head's list. */
  private pick(mix: string): void {
    if (!this.now) return;
    if (mix === "") { this.from = this.now.mix.mix; this.empty(); }
    this.adding = mix === "";
    this.now.picked.set(this.owner, mix);
    this.restart();
  }

  /** A new mix starts with nothing in it. The first one of all keeps what was left, as the way in says it does. */
  private empty(): void {
    if (this.now?.view.mixes.length) this.drafts.drop("");
    if (this.now) this.now.named = null;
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
    const { now } = this;
    if (!now) return;
    this.forecast.try(now.trying(false));
    this.saved.try(now.day.running === now.mix.mix ? [] : now.trying(true));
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

  private tune(r: Ref): void {
    if (this.now) this.drafts.tune(this.now.mix.mix, keyOf(r));
  }

  /** An edit of one job's share, whose row is then the open one. */
  private share(r: Ref, how: (parts: readonly Part[]) => Part[], going: boolean): void {
    this.tune(r);
    this.edit((d) => stepped(d, how(d.now), going));
  }

  private restart(): void {
    this.quiet();
    this.allStores = false;
    this.short = null;
    this.foresee();
    this.redraw();
    this.body.scrollTop = 0;
  }

  /** Forgets what was asked and what came of it. */
  private quiet(): void {
    this.said.textContent = "";
    this.asking = null;
    this.retry = null;
  }

  private ask(asking: Asking["kind"] | null): void {
    this.quiet();
    this.asking = asking;
    this.redraw();
  }

  private sheetShown(now: Editing): Asking | null {
    if (this.asking === null) return null;
    const { people, mixes, ruled } = now.users;
    if (this.asking === "delete") return { kind: "delete", mix: now.mix.name, ruled, users: [...people, ...mixes] };
    const parts = now.draft.now;
    return { kind: "more", name: now.name, users: people, evenly: !alike(parts, evenly(parts, now.finished)), saveNew: !now.stopped && kept(parts).length > 0, drop: !now.unsaved };
  }

  private async save(): Promise<void> {
    if (!this.now) return;
    const { unsaved } = this.now, from = this.now.mix.mix, doing = this.now.saving();
    await this.send(doing, from, () => { if (unsaved) this.back(doing); }, () => this.save());
  }

  /** A name is kept at once, with the mix as saved: what isn't saved stays a draft. */
  private async rename(name: string): Promise<void> {
    if (!this.now || name === this.now.name) return;
    const { mix, unsaved } = this.now;
    if (unsaved) { this.now.named = name; this.redraw(); return; }
    await this.send([{ kind: "save_mix", mix: mix.mix, name, parts: mix.parts }], null, () => {}, () => this.rename(name));
  }

  private async saveAs(name: string): Promise<void> {
    if (!this.now) return;
    const { unsaved, mix } = this.now, from = mix.mix, { owner } = this;
    const doing = this.now.savingAsNew(name === "" || name === mix.name ? this.now.given : name);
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
  private async send(doing: Action[], from: string | null, done: () => void, again: () => Promise<void>): Promise<void> {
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
        if (from !== null && (action.kind === "save_mix" || action.kind === "delete_mix")) this.drafts.drop(from);
      }
      done();
    } catch {
      this.retry = () => { void again(); };
    } finally {
      this.saving = false;
      this.foresee();
      this.redraw();
    }
  }

  private redraw(): void {
    const { now, ctx } = this;
    if (!now) return;
    const { view, mix, day, draft } = now;
    const { after } = this.forecast;
    const open = this.drafts.tuned(mix.mix);
    const elsewhere = this.drafts.elsewhere(mix.mix, mix.parts);
    this.title.textContent = day.owner === view.days[0]?.owner ? ctx.word("your_day") : dayName(ctx, day);
    this.head.draw({ view, people: view.days.map((d) => ({ id: d.owner, text: d.name })), owner: day.owner, name: now.unsaved && kept(draft.now).length === 0 ? ctx.word("new_mix") : now.name, state: stateOf(ctx, now) });
    const s = shown(ctx, now, this.saved.after, after, open);
    this.bar.draw({ view, bar: s.bar, parts: draft.now, chosen: s.open, idle: s.idle });
    this.goal.draw(s.sides, this.short);
    const food = this.still.say(new Map([[day.owner, day.doing ?? ""]])).get(day.owner)!;
    this.notice.textContent = now.stopped && mix.retired ? ctx.word("retired_mix", { card: mix.retired.name }) : food;
    this.notice.hidden = this.notice.textContent === "";
    this.notice.classList.toggle("getting-food", !now.stopped);
    this.node.classList.toggle("cannot-run", now.stopped);
    this.node.setAttribute("aria-busy", String(this.forecast.waiting));
    this.twice.draw(elsewhere ? { saved: mix.parts, mine: draft.now } : null);
    this.rows.draw(s.rows, s.idle.idle, this.allStores ? [...s.falling, ...s.other] : s.falling, mix.name);
    this.more.hidden = s.other.length === 0;
    this.more.setAttribute("aria-expanded", String(this.allStores));
    this.more.textContent = ctx.word("other_stores", { n: String(s.other.length) });
    const offers = offered(view, mix, draft.now).map((ref) => ({ ref, name: nameOf(view, mix, ref) }));
    const shows = this.short === null ? this.adding ? offers : null : makersOf(view, this.short).map((ref) => ({ ref, name: nameOf(view, mix, ref) }));
    this.tiles.draw(view, shows);
    this.plan.draw(view);
    const unanswered = this.retry !== null;
    this.foot.draw({
      rules: rulesOpen(view), more: kept(draft.now).length > 0 || !now.unsaved, add: offers.length > 0 || this.adding, adding: this.adding,
      undo: draft.steps.length > 0, save: unanswered || now.saving().length > 0 && kept(draft.now).length > 0 && !elsewhere, saving: this.saving,
    });
    if (this.forecast.refused) this.said.textContent = whyNot(ctx, this.forecast.refused);
    this.sheet.draw(this.sheetShown(now), unanswered, this.asking ? this.said.textContent : "");
    if (unanswered && !this.asking) noAnswer(ctx, this.said, this.foot.save);
    this.said.hidden = this.asking !== null || this.said.textContent === "";
  }
}

const savedAs = (doing: readonly Action[]): string => doing.flatMap((a) => (a.kind === "save_mix" ? [a.mix] : []))[0]!;
