// The list of mixes, the one for the whole game: the running one first with its edge, the chosen one ticked, a press on one puts
// it to work, Edit beside it and New mix at the foot. It opens from the button it is given.
import { el, keyed, setText, tapFeedback } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { wishes } from "../../shell/turn/wishes";
import { Doing } from "../../work/doing";
import { holding, hoursOn } from "../../work/facts";
import { drop } from "../../shell/pick/drop";
import { bentSaid, drawBent, keptOutSaid } from "../bent";
import type { Drafts } from "../drafts";
import { stoppedSaid } from "../says";
import { noMixOn } from "../facts";
import { afterRule, ruleAhead } from "../../queue/entries";
import { listed, ofTown } from "../shares";
import { jobsSaid } from "./jobs";
import { personOf, placeList, placesOf } from "./places";
import { dayHurt } from "../../party/hurt";
import { closes, opens, sounds } from "../../sound/press";

type Mix = View["mixes"][number];

/** The rule that runs what the day is on, by its number in their list. */
export const byRule = (ctx: ScreenContext, day: View["days"][number]): string[] =>
  (day.rule_on === null ? [] : [ctx.word("mix_by_rule", { n: String(day.rule_on + 1) })]);

/** The name of the job that has the day's hands, where one is known. */
export const jobInHand = (view: View, day: View["days"][number]): string | undefined =>
  view.cards.find((c) => c.card === holding(view, day))?.name ?? (day === view.days[0] ? hoursOn(view)?.name : undefined);

/** What a mix says while a job has the hands, which is never that it is on (SC78): the rule's number where a rule has them (1023), else
 *  the job's name. Nothing in a hurt day. */
export const afterJob = (ctx: ScreenContext, view: View, day: View["days"][number]): string => {
  if (dayHurt(ctx, view, day)) return "";
  const rule = ruleAhead(day);
  if (rule !== null) return afterRule(ctx, rule);
  return ctx.word("rule_after", { job: jobInHand(view, day) ?? "\u2014" });
};

/** Stands for the name in the word, so that the rule after it can be set small. */
const MARK = "\u0001";

export interface Ruled { name: string; rule: string; at: number }

/** What a rule runs while it has the hands, a job or a mix, by name, with the rule's number to stand small after it (SC37). */
export function ruled(ctx: ScreenContext, view: View, day: View["days"][number]): Ruled | null {
  if (day.rule_on === null) return null;
  const name = day.job !== null ? view.cards.find((c) => c.card === day.job)?.name : view.mixes.find((m) => m.mix === day.running)?.name;
  if (name === undefined) return null;
  const [pre = "", post = ""] = ctx.word("run_by_rule", { name: MARK, n: String(day.rule_on + 1) }).split(MARK);
  return { name: pre + name, rule: post, at: day.rule_on };
}

export function sayRuled(node: HTMLElement, by: Ruled): void {
  if (node.textContent !== by.name + by.rule || node.children.length === 0) node.replaceChildren(by.name, el("small", "th-by", by.rule));
}

/** The first row while a rule runs a job, which is no mix to pick. A press opens the rule. A mix that a rule runs says so in its own row. */
function ruleRow(ctx: ScreenContext, press: () => void): { node: HTMLElement; draw(by: Ruled, down: boolean): void } {
  const node = el("li", "tq-row on"), pick = el("button", "tq-pick"), words = el("span", "tq-words"), name = el("span", "tq-name"), note = el("small", "tq-note");
  const tick = el("i");
  pick.type = "button";
  tick.setAttribute("aria-hidden", "true");
  words.append(name, " ", note);
  pick.append(tick, words);
  node.append(pick);
  pick.addEventListener("click", press);
  opens(pick);
  return { node, draw: (by, down) => { sayRuled(name, by); setText(note, down ? "" : ctx.word("rule_on")); } };
}

/** The town's work, for a person in town: a press takes their mix off (SC41). */
function townRow(ctx: ScreenContext, press: () => void): { node: HTMLElement; draw(view: View, day: View["days"][number]): void } {
  const node = el("li", "tq-row"), pick = el("button", "tq-pick"), words = el("span", "tq-words"), name = el("span", "tq-name"), note = el("small", "tq-note"), does = el("small", "tq-jobs");
  const tick = el("i");
  pick.type = "button";
  tick.setAttribute("aria-hidden", "true");
  words.append(name, " ", note, " ", does);
  pick.append(tick, words);
  node.append(pick);
  pick.addEventListener("click", press);
  return { node, draw: (view, day) => {
    const chosen = day.active === null;
    const job = holding(view, day);
    node.classList.toggle("on", day.running === null && job === null && day.crew_has === null);
    pick.setAttribute("aria-pressed", String(chosen));
    setText(tick, chosen ? "\u2713" : "");
    setText(name, ctx.word("town_mix"));
    // under a job it says that it comes after, as a mix does, and what it does stands where a mix's jobs do
    const held = chosen && (job !== null || ruleAhead(day) !== null);
    setText(note, held ? afterJob(ctx, view, day) : ctx.word("town_open"));
    does.hidden = !held;
    setText(does, held ? ctx.word("town_open") : "");
  } };
}

interface Row { node: HTMLElement; draw(mix: Mix, view: View, owner: string, who: View["people"][number] | undefined): void }

export interface MixList {
  /** The button it was given, and the list it opens. */
  node: HTMLElement;
  /** Why the last mix picked wasn't put to work. */
  said: HTMLElement;
  draw(view: View, owner: string): void;
  shut(): void;
}

/** The mixes in the list of `day`, the running one first: `had` is one they had before, which stands before it whatever it holds. */
function mixesFor(view: View, day: View["days"][number] | undefined, drafts: Drafts, had: string | null): Mix[] {
  const runs = day?.running ?? day?.active;
  // an emptied mix is offered by what its draft has in it (808)
  const offered = view.mixes.filter((m) => {
    const held = m.parts.length === 0 ? { ...m, parts: drafts.work(m.mix) } : m;
    return !day || m.mix === runs || m.mix === day.active || m.mix === had || listed({ cards: view.cards, mixes: view.mixes.map((x) => (x === m ? held : x)) }, day, held);
  });
  const rank = (m: Mix): number => (m.mix === had ? 2 : Number(m.mix === runs));
  return offered.sort((a, b) => rank(b) - rank(a));
}

export function mixList(ctx: ScreenContext, drafts: Drafts, handle: HTMLButtonElement, on: { edit(owner: string, mix: string): void; town?(owner: string): void; place(panel: HTMLElement): void; className: string }): MixList {
  const held = drop(handle, on.className, on.place);
  const list = el("ul", "tq-rows"), foot = el("div", "tq-foot");
  const doing = new Doing(ctx, () => { handle.setAttribute("aria-busy", String(doing.busy)); });
  const wish = wishes(ctx.actions, doing);
  let rows = new Map<string, Row>(), owner = "";
  const button = (className: string, press: () => void): HTMLButtonElement => {
    const b = el("button", `quiet-button ${className}`);
    b.type = "button";
    b.addEventListener("click", press);
    return b;
  };
  const shut = (): void => { held.popup.shut(); handle.focus(); };
  let at = 0;
  const top = ruleRow(ctx, () => { shut(); ctx.goTo({ page: "rules", id: owner, rule: at }); });
  const town = townRow(ctx, () => {
    tapFeedback();
    shut();
    const whose = owner;
    on.town?.(whose);
    wish((view) => (view.days.find((d) => d.owner === whose)?.active ? { kind: "run_mix", owner: whose, mix: null } : null));
  });
  const added = opens(button("mix-new", () => { shut(); on.edit(owner, ""); }));
  const close = closes(button("tq-close", shut));
  foot.append(added, close);
  held.panel.append(list, foot);
  handle.addEventListener("click", () => {
    if (held.popup.open) (list.querySelector<HTMLElement>(".tq-pick[aria-pressed=\"true\"]") ?? added).focus({ preventScroll: true });
  });

  const hooks = {
    pick: (mix: string): void => {
      tapFeedback();
      shut();
      const whose = owner;
      wish((view) => (mix === (view.days.find((d) => d.owner === whose) ?? view.days[0])?.active ? null : { kind: "run_mix", owner: whose, mix }));
    },
    edit: (mix: string): void => { shut(); on.edit(owner, mix); },
  };

  const places = placeList(ctx, list, {
    move: (who, to) => {
      tapFeedback();
      shut();
      on.town?.(owner);
      wish((view) => (view.people.find((p) => p.person === who)?.in_group?.owner === to ? null : { kind: "place_people", person_ids: [who], goes_to: to }));
    },
    edit: (to, mix) => { shut(); on.edit(to, mix); },
  });
  return {
    node: held.node,
    said: doing.said,
    shut: () => { held.popup.shut(); },
    draw: (next, whose) => {
      owner = whose;
      doing.draw();
      const day = next.days.find((d) => d.owner === whose);
      const who = personOf(next, day), there = placesOf(next, who, day);
      // the mix they had before stays theirs to go back to, the first of the mixes
      const had = who ? day!.own_mix : null;
      const mixes = mixesFor(next, day, drafts, had);
      const focused = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
      const by = day && day.job !== null ? ruled(ctx, next, day) : null;
      if (by) { at = by.at; top.draw(by, dayHurt(ctx, next, day!)); }
      rows = keyed<Mix | null, Row | typeof top>(list, by ? [null, ...mixes] : mixes, (m) => m?.mix ?? "", rows, (m) => (m ? row(ctx, drafts, hooks) : top)) as Map<string, Row>;
      for (const m of mixes) rows.get(m.mix)!.draw(m, next, whose, who);
      places(next, who, there);   // over the rest
      // the rows of where they can be have the town's work in them
      if (day && ofTown(next, day) && there.length === 0) {
        list.prepend(town.node);
        town.draw(next, day);
      } else town.node.remove();
      if (focused?.isConnected && document.activeElement !== focused) focused.focus({ preventScroll: true });
      held.panel.setAttribute("aria-label", ctx.word("heading/which_mix"));
      setText(added, ctx.word("new_mix"));
      setText(close, ctx.word("close"));
      held.popup.follow();
    },
  };
}

function row(ctx: ScreenContext, drafts: Drafts, on: { pick(mix: string): void; edit(mix: string): void }): Row {
  const node = el("li", "tq-row"), pick = el("button", "tq-pick"), side = el("button", "tq-side");
  const tick = el("i"), words = el("span", "tq-words"), name = el("span", "tq-name"), note = el("small", "tq-note"), does = jobsSaid(ctx), why = el("small", "tq-stopped"), bent = el("span", "bent");
  let id = "", waits = false, out = false;
  pick.type = side.type = "button";
  tick.setAttribute("aria-hidden", "true");
  words.append(name, " ", note, " ", why, " ", does.jobs, does.bar, bent);
  opens(side);
  pick.append(tick, words);
  node.append(pick, side);
  pick.addEventListener("click", () => { if (!out) (waits ? on.edit : on.pick)(id); });
  side.addEventListener("click", () => { on.edit(id); });
  return {
    node,
    draw: (mix, view, owner, who) => {
      id = mix.mix;
      waits = mix.parts.length === 0 && drafts.work(id).length > 0;   // nothing saved to put to work: the press opens the draft
      const day = view.days.find((d) => d.owner === owner), kept = keptOutSaid(ctx, view, day, id);
      out = kept !== "";
      sounds(pick, waits || out ? "silent" : null);
      pick.setAttribute("aria-disabled", String(out));
      drawBent(bent, who && !out ? bentSaid(ctx, view, who, owner, mix.parts) : []);
      const runs = day?.running === id, chosen = day?.active === id;
      const stopped = stoppedSaid(ctx, mix) || kept, held = day !== undefined && holding(view, day) !== null && (day.running ?? day.active) === id, off = runs && noMixOn(day);
      const down = day !== undefined && dayHurt(ctx, view, day);
      node.classList.toggle("on", runs && !held && !off && !stopped && !down);
      node.classList.toggle("stopped", stopped !== "");
      setText(why, stopped);
      why.hidden = stopped === "";
      pick.setAttribute("aria-pressed", String(chosen));
      setText(tick, chosen ? "\u2713" : "");
      setText(name, mix.name);
      setText(side, ctx.word("edit"));
      side.setAttribute("aria-label", `${ctx.word("edit")}: ${mix.name}`);
      side.classList.toggle("glow", mix.retired !== null);
      const rule = ruleAhead(day), behind = chosen && !runs && day !== undefined && rule !== null;   // a rule runs another mix
      const notes = [
        ...(stopped || down ? [] : held ? [afterJob(ctx, view, day), ...(runs && rule === null ? byRule(ctx, day) : [])] : runs && !off ? [ctx.word("rule_on"), ...byRule(ctx, day)] : []),
        ...(behind ? (stopped || held || down ? [] : [afterRule(ctx, rule)]) : chosen && !runs && day?.running ? [ctx.word("rule_else")] : []),
        ...(drafts.has(id) ? [ctx.word("draft")] : []),
        ...view.days.filter((d) => d.owner !== owner && d.active === id).map((d) => d.name),
      ].join(", ");
      setText(note, notes);
      note.hidden = notes === "";
      does.draw(view, day, mix);
    },
  };
}
