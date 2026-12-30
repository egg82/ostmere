// The mix editor (SC37 to SC43): one person's day, the jobs of one mix with one of them open, and what an edit does.
import { el } from "../../ui/dom";
import type { DayLeft, Screen, ScreenContext, View } from "../shell/screen";
import { noAnswer, whyNot } from "../shell/refusal";
import { wide } from "../frame/scroll";
import { addTiles } from "./editor/add";
import { goalLine } from "./editor/after";
import { askSheet, type Asking } from "./editor/ask";
import { CrewBack } from "./editor/crewback";
import { dayBar } from "./bar";
import { edited, stepped, undone, type Draft, type Drafts } from "./drafts";
import { Editing } from "./editing";
import { dayName } from "./entry";
import { idleIn, nameOf } from "./facts";
import { mixFoot } from "./editor/foot";
import { Forecast, Way } from "./forecast";
import { mixHead } from "./head";
import { afterJob } from "./list/list";
import { makersOf, offered } from "./editor/offered";
import { shareRows } from "./editor/rows";
import { inView, MixSends } from "./editor/sends";
import { counted, dragged, evenly, kept, keyOf, listedDays, movedPart, nudged, past, refOf, shareOf, takenOut, withShare, type Part, type Ref } from "./shares";
import { dayIdle, headName, idleSaid, shown, stateOf, townIdle } from "./editor/shown";
import { NEW_TOWN, townPart, withNew } from "./editor/town";
import { conflict } from "./editor/twice";
import { rulesOpen } from "./rules/ruleset";

export class MixPage extends MixSends implements Screen {
  readonly node = el("main", "mix-page");
  private readonly title = el("h1", "heard-only");
  private readonly body = el("div", "mix-body");
  private readonly under = el("div", "mt-under");
  private readonly more = el("button", "quiet-button mt-stores");
  private readonly forecast: Forecast;
  /** The mix as saved. */
  private readonly saved: Forecast;
  /** What `saved` was last asked about. */
  private recalled = "";
  private readonly head;
  private readonly bar;
  private readonly goal;
  private readonly rows;
  private readonly tiles;
  private readonly foot;
  private readonly twice;
  private readonly who;
  /** The mix to open on, until a view is there to open it. */
  private wanted: string | null = null;
  /** `wanted` is what a link out of this page left. */
  private resumed = false;
  /** Whether the jobs to add are up where they stand behind "Add job", as they do but on a wide page. Null: until the next draw has the mix. */
  private adding: boolean | null = false;
  /** The store whose makers the tiles show, in place of all that could be added. */
  private short: string | null = null;
  private allStores = false;
  private readonly sheet;
  readonly via = new CrewBack((left) => { this.resume(left); if (this.now) this.draw(this.now.view); });

  constructor(ctx: ScreenContext, drafts: Drafts, close: () => void) {
    super(ctx, drafts, close);
    const way = new Way(); // the two previews are out one at a time, in the order they were asked
    this.forecast = new Forecast(ctx.actions, () => { this.redraw(); }, false, way);
    this.saved = new Forecast(ctx.actions, () => { this.redraw(); }, true, way);
    this.head = mixHead(ctx, drafts, {
      back: () => { if (!this.via.back()) close(); }, person: (id) => { this.via.drop(); this.turn(id); },
      crew: (id) => { this.via.keep(ctx.visited.day); this.turn(id); },
      mix: (owner, id) => { this.via.drop(); this.owner = owner; if (this.now) this.now.owner = owner; this.pick(id); },
      town: (owner) => { this.now?.picked.delete(owner); drafts.leave(owner); this.restart(); },
    });
    this.bar = dayBar(ctx, (i, to, going) => {
      const part = this.now?.draft.now[i];
      if (part) this.tune(refOf(part));
      const aside = this.now?.aside ?? null;
      // by its place among those that count; the one aside has its grip on the border before it
      return this.edit((d) => stepped(d, past(d.now, aside, (rest) => dragged(rest, rest.filter((p) => d.now.indexOf(p) <= i).length - 1, to)), going));
    }, (i) => {
      const part = this.now?.draft.now[i];
      if (part) this.openRow(refOf(part));
    });
    this.goal = goalLine(ctx, (store) => { this.short = this.short === store ? null : store; this.adding = false; this.redraw(); });
    this.rows = shareRows(ctx, {
      open: (r) => { this.openRow(r); },
      nudge: (r, way, going) => { this.share(r, (parts) => nudged(parts, r, way), going); },
      set: (r, share) => { this.share(r, (parts) => withShare(parts, r, share), false); },
      out: (r) => { this.edit((d) => stepped(d, takenOut(d.now, r), false)); this.rows.focus(null); },
      move: (key, to) => { this.edit((d) => stepped(d, movedPart(d.now, key, to), false)); },
    });
    this.tiles = addTiles(ctx, (r) => {
      // a maker that the mix has already is only opened
      if (this.short !== null && this.now && shareOf(this.now.draft.now, r) > 0) { this.short = null; this.openRow(r); return; }
      this.share(r, (parts) => this.now?.joins(parts, r) ?? [...parts], false);
    }, () => (wide() ? this.tiles.node.querySelector<HTMLElement>(".mix-tile") ?? this.foot.more : this.foot.add));
    this.foot = mixFoot(ctx, {
      rules: () => { ctx.goTo({ page: "rules", id: this.owner }); }, more: () => { this.ask("more"); },
      add: () => { this.adding = !this.adding; this.short = null; this.redraw(); },
      undo: () => { if (this.now?.draft.steps.length) this.edit(undone); else this.who.takeBack(this.owner); }, save: () => { if (this.retry) this.retry(); else void this.save(); }, nobody: () => { this.adding = false; this.short = null; this.redraw(); this.who.nobody(); }, copy: () => { if (this.retry) this.retry(); else void this.save(true); },
    });
    this.sheet = askSheet(ctx, {
      rename: (name) => { void this.rename(name); }, saveNew: (name) => { void this.saveAs(name).then(() => { if (!this.asking) this.foot.more.focus(); }); }, drop: () => { this.ask("delete"); },
      evenly: () => { this.ask(null); this.edit((d) => stepped(d, past(d.now, this.now?.aside ?? null, (rest) => evenly(rest, this.now?.finished ?? [])), false)); },
      yes: () => { void this.dropAsked(); }, no: () => { this.ask(null); this.foot.more.focus(); },
    });
    this.who = townPart(ctx, (move, done) => this.send([move], null, done), (people) => { this.pickPeople(people); });
    this.twice = conflict(ctx, {
      take: () => { if (this.now) this.drafts.drop(this.now.mix.mix); this.restart(); },
      keep: () => { this.edit((d) => ({ ...d, from: this.now?.mix.parts ?? d.from })); },
    });
    this.said.setAttribute("role", "status");
    this.more.type = "button";
    this.more.addEventListener("click", () => { this.allStores = !this.allStores; this.redraw(); });
    this.body.append(this.step, this.notice, this.twice.node, this.rows.node, this.who.node, this.rows.rest, this.more);
    this.under.append(this.said, this.tiles.node, this.foot.node);
    this.node.append(this.title, this.head.node, this.bar.node, this.goal.node, this.body, this.under, this.sheet.node);
  }

  /** Opens on this person's day, on this mix where one is asked for: "" is a new one, and `made` is told what it was saved as. */
  show(owner: string, mix?: string, made?: (mix: string) => void): void {
    this.owner = owner;
    this.wanted = mix ?? null;
    this.made = made ?? null;
    this.from = null;
    this.resumed = false;
    this.recalled = "";
    this.now?.picked.delete(owner); this.who.arrive();
    if (this.now) { this.now.townPeople = []; this.now.owner = owner; this.restart(); }
    this.adding = null;   // after the restart, which still has the mix of before
  }

  /** As a link out of it left the page: a new mix keeps what is in it. */
  resume({ owner, mix, from, made }: DayLeft): void {
    const people = this.now?.townPeople ?? [];
    this.show(owner, mix, made ?? undefined);
    if (this.now) this.now.townPeople = people;
    this.from = from ?? null;
    this.resumed = true;
  }

  private turn(owner: string): void {
    this.owner = owner;
    this.adding = null;
    if (this.now) { this.now.owner = owner; this.restart(); }
  }

  /** From the head's list. */
  private pick(mix: string): void {
    if (!this.now) return;
    if (mix === "") { this.from = this.now.mix.mix; this.empty(); }
    this.adding = null;
    this.now.picked.set(this.owner, mix);
    this.restart();
  }

  /** A new mix starts with nothing in it. The first one of all keeps what was left, as the way in says it does. */
  private empty(): void {
    if (this.now?.view.mixes.length) this.drafts.drop("");
    if (this.now) this.now.named = this.now.townName = null;
  }

  draw(view: View): void {
    const news = this.now?.view.actions !== view.actions;
    this.now ??= new Editing(view, this.drafts);
    this.now.view = view = withNew(view, this.owner, this.now.townName ?? this.ctx.word("new_town_mix"), this.now.townPeople);
    if (!view.days.some((d) => d.owner === this.owner)) this.owner = view.days[0]?.owner ?? "";
    this.now.owner = this.owner;
    let wanted = this.wanted;
    this.wanted = null;
    // what was left may be gone, or no longer this row's: then it is the one that runs
    if (this.resumed && wanted !== null && !this.now.has(wanted)) { wanted = null; this.from = this.made = null; }
    if (wanted !== null) this.now.picked.set(this.owner, wanted);
    if (wanted === "" && !this.resumed) this.empty();
    this.follow();
    if (news || wanted !== null) this.foresee();
    this.redraw();
    if (news && this.retry && this.unanswered && inView(view.mixes, this.unanswered)) this.retry();
  }

  /** A save that got no answer may be in this view: its draft is done, or goes on with the mix that it made. */
  private follow(): void {
    const now = this.now!, { went } = this.drafts;
    this.drafts.landed(now.view.mixes);
    if (went.size === 0) return;
    // what was said of it as not yet saved, that the town had moved on, is not said of it now
    this.forecast.try(null);
    const on = now.mix.mix, to = went.get(on);
    if (to !== undefined && to !== on) now.picked.set(this.owner, to);
    went.clear();
  }

  protected foresee(): void {
    const { now } = this;
    if (!now) return;
    this.recall(now);
    this.forecast.try(edited(now.draft) || now.unsaved && !now.untouched ? now.trying(false) : null);
  }

  /** Asks about the mix as saved once for each mix that is opened and again only when the town has been acted on. */
  private recall(now: Editing): void {
    const whose = `${now.owner} ${now.mix.mix}`, key = `${whose} ${now.view.actions}`;
    if (key === this.recalled) return;
    if (!this.recalled.startsWith(`${whose} `)) this.saved.try(null);
    this.recalled = key;
    this.saved.try(now.trying(true));
  }

  /** False: it changed nothing. */
  private edit(how: (d: Draft) => Draft): boolean {
    if (!this.now) return false;
    const was = this.now.draft, next = how(was);
    this.drafts.keep(this.now.mix.mix, { ...next, owner: this.now.day.owner });
    this.quiet();
    this.foresee();
    this.redraw();
    return next !== was;
  }

  private tune(r: Ref): void {
    if (this.now) this.drafts.tune(this.now.mix.mix, keyOf(r));
  }

  private openRow(r: Ref): void {
    this.tune(r);
    this.redraw();
    this.rows.focus(r);
  }

  /** An edit of one job's share, whose row is then the open one. */
  private share(r: Ref, how: (parts: readonly Part[]) => Part[], going: boolean): void {
    this.tune(r);
    this.edit((d) => stepped(d, past(d.now, this.now?.aside ?? null, how, r), going));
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

  protected redraw(): void {
    const { now, ctx } = this;
    if (!now) return;
    const { view, mix, day, draft } = now;
    // until the edit's own answer is in, and with nothing edited, what the mix comes to is what it came to as saved
    const saved = now.unsaved ? null : this.saved.after;
    const after = (edited(draft) || now.unsaved ? this.forecast.after : null) ?? saved;
    const open = this.drafts.tuned(mix.mix);
    const elsewhere = !now.unsaved && this.drafts.elsewhere(mix.mix, mix.parts);
    this.title.textContent = day.owner === view.days[0]?.owner ? ctx.word("your_day") : dayName(ctx, day);
    this.head.draw({ view, people: [...new Set([...listedDays(view), day])].map((d) => ({ id: d.owner, text: d.name })), owner: day.owner, mix: mix.mix, name: headName(ctx, now, this.forecast.after), state: day.job === null ? stateOf(ctx, now) : (day.running ?? day.active) === mix.mix || now.onTown ? afterJob(ctx, view, day) : "", users: now.users.people });
    // an edit's own forecast, or else that of the mix as saved where it isn't the one running
    const pending = edited(draft) || now.unsaved ? this.forecast.pending : day.running !== mix.mix && this.saved.pending;
    const s = shown(ctx, now, saved, after, pending, open);
    this.bar.draw({ view, bar: s.bar, parts: counted(draft.now, now.aside), chosen: s.open, idle: s.idle, still: s.still, town: townIdle(now) });
    this.goal.draw(s.sides, saved, this.short);
    this.tell(now);
    this.node.classList.toggle("cannot-run", now.stopped);
    this.node.setAttribute("aria-busy", String(this.forecast.waiting));
    this.twice.draw(elsewhere ? { saved: mix.parts, mine: draft.now } : null);
    this.rows.parts.draw(view, day.owner, now.seeded ? mix.parts : []);
    this.rows.draw(s.rows, idleSaid(dayIdle(view, day, now.seeded ? draft : null), counted(draft.now, now.aside), s.idle), this.allStores ? [...s.falling, ...s.other] : s.falling, mix.name, townIdle(now));
    this.more.hidden = s.other.length === 0;
    this.more.setAttribute("aria-expanded", String(this.allStores));
    this.more.textContent = ctx.word("other_stores", { n: String(s.other.length) });
    const offers = offered(view, mix, draft.now, day).map((ref) => {
      const card = view.cards.find((c) => ref.kind === "card" && c.card === ref.id); return { ref, name: nameOf(view, mix, ref), hour: card?.hour ?? card?.round_hour };
    });
    const empty = kept(draft.now).length === 0, adding = wide() || (this.adding = empty || (this.adding ?? false));   // an empty mix has them up, and they stay for a second pick
    const shows = this.short === null ? adding ? offers : null : makersOf(view, this.short, day).map((ref) => ({ ref, name: nameOf(view, mix, ref) }));
    this.tiles.draw(view, shows);
    this.who.draw(view, now.town, { day, parts: draft.now });
    const unanswered = this.retry !== null;
    const save = unanswered || now.saving().length > 0 && !elsewhere;
    // a copy that got no answer is asked again by the button that sent it
    const copying = unanswered && this.unanswered?.kind === "save_own", copy = save && (copying || !unanswered && now.shared);
    this.foot.draw({
      rules: rulesOpen(view) && day.owner !== NEW_TOWN, more: now.town !== null || kept(draft.now).length > 0 || !now.unsaved, add: !wide() && !empty && (offers.length > 0 || adding), adding,
      undo: draft.steps.length > 0 || this.who.moved(day.owner), save: save && !copying && !(this.saving && this.drafts.onItsWay(mix.mix)) || now.nobody, nobody: now.nobody, copy, saving: this.saving, retrying: unanswered,
    });
    if (this.forecast.refused) this.said.textContent = whyNot(ctx, this.forecast.refused);
    if (this.node.isConnected) ctx.visited.day = { owner: this.owner, mix: mix.mix, from: this.from, made: this.made };
    this.sheet.draw(this.asking && now.asked(this.asking, this.forecast.after), unanswered, this.asking ? this.said.textContent : "");
    if (unanswered && !this.asking) noAnswer(ctx, this.said, copying ? this.foot.copy : this.foot.save);
    this.said.hidden = this.asking !== null || this.said.textContent === "";
  }
}
