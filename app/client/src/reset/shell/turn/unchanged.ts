// Whether what an action acts on reads the same in the view it was pressed in and in the one held when its turn comes: the thing
// itself, and not its progress, a countdown, or how much is in store beyond what decides whether it can be paid. Only the server
// says whether it can be done. Null: not sure, or what was pressed isn't there.
// One card or mix put into the list is asked about alone, and the list is made again around it (turn/meant.ts).
import type { Wire } from "../../../api/reset";
import { entryOf } from "../../queue/entries";
import type { Action } from "../actions";
import type { View } from "../screen";
import { made, type Meant } from "./meant";

export function stands(action: Action, then: View, now: View): boolean {
  const before = reading(action, then);
  return before !== null && JSON.stringify(before) === JSON.stringify(reading(action, now));
}

/** The list made again from the view held at its turn. Null: it goes as pressed. */
export function again(meant: Meant, then: View, now: View): Action | null {
  const read = (view: View): unknown => ("mix" in meant ? mix(view, meant.mix) : card(view, meant.card));
  const before = read(then);
  return before !== null && JSON.stringify(before) === JSON.stringify(read(now)) ? made(now, meant) : null;
}

function reading(action: Action, view: View): unknown {
  switch (action.kind) {
    // coats, food and hurts go with whoever is out, so with people picked that is part of it
    case "send": return all([card(view, action.card), action.person_ids.length > 0 ? view.cards.map((c) => ids(c.out)) : []]);
    case "change_setting": return setting(view, action.card, action.setting);
    case "answer": return question(view, action.question);
    case "save_mix": return { mix: mix(view, action.mix) ?? "new" };
    case "run_mix": return all([mix(view, action.mix), ruled(view, action.owner)]);
    case "delete_mix": return all([mix(view, action.mix), holders(view, action.mix)]);
    case "set_rules": return ruled(view, action.owner)?.rules ?? null;
    case "set_queue": return queue(view, action);
    // the page sends none of these, and a scene takes its turn's count without being asked about
    case "place_person":
    case "set_order":
    case "split_store":
    case "pay_bill":
    case "scene_shown": return null;
  }
}

const all = (parts: unknown[]): unknown[] | null => (parts.includes(null) ? null : parts);
const ids = (things: Wire["Thing"][]): string[] => things.map((t) => t.id);

const block = (b: Wire["Block"] | null): unknown => b && [b.reason, b.unmet, b.short.map((s) => s.store), b.waits_for];

const party = (p: Wire["Party"] | null): unknown =>
  p && [ids(p.going), p.along, p.unnamed, p.odds, p.others.map((o) => [o.person, o.kept]), block(p.blocked), p.cannot_go, p.cold, p.coats,
    p.food_units, p.fuel, p.hurts.map((h) => h.person)];

const price = (rows: Wire["Price"][]): unknown =>
  rows.map((p) => [p.store, p.need_units, p.have_units === null ? null : p.have_units >= p.need_units]);

function card(view: View, id: string): unknown {
  const c = view.cards.find((x) => x.card === id);
  if (!c) return null;
  const queued = view.queued.flatMap((row, at) => (row.kind !== "mix" && row.card === id ? [[entryOf(row), at === view.queued_on]] : []));
  return [c.name, c.paragraphs, c.at_place?.id, c.stage, c.stages, price(c.price), c.price_if_tapped, c.ready_at === null, c.back_at === null,
    ids(c.out), c.least, c.most, party(c.if_empty), c.usual, c.settings, c.one_tap, c.nobody_on, block(c.blocked), c.unmet_need, c.queue_as,
    c.opens_at === null, c.times, queued];
}

function setting(view: View, id: string, one: string): unknown {
  const rows = view.cards.find((c) => c.card === id)?.settings.filter((s) => s.setting === one) ?? [];
  return rows.length > 0 ? rows : null;
}

function question(view: View, id: string): unknown {
  const asked = view.questions.find((q) => q.question === id);
  const q = asked ?? view.changeable.find((x) => x.question === id);
  if (!q) return null;
  return [q.paragraphs, q.told, asked && [asked.place, asked.holds, asked.soon, asked.again],
    q.answers.map((a) => [a.answer, a.button, a.sections, price(a.cost), a.cost_work, block(a.blocked), a.stands])];
}

function mix(view: View, id: string): unknown {
  const m = view.mixes.find((x) => x.mix === id);
  return m ? [m.name, m.parts, m.retired?.id] : null;
}

function ruled(view: View, owner: string): { active: string | null; rules: unknown } | null {
  const day = view.days.find((d) => d.owner === owner);
  return day ? { active: day.active, rules: day.rules } : null;
}

/** Whoever and whatever a deleted mix would be taken from. */
const holders = (view: View, id: string): unknown => [
  view.mixes.filter((m) => m.parts.some((p) => p.kind === "mix" && p.mix === id)).map((m) => m.mix),
  view.days.map((d) => [d.owner, d.active === id, d.rules.filter((r) => r.kind === "mix" && r.mix === id)]),
  view.queued.map((row) => row.kind === "mix" && row.mix === id),
];

/** The list that is being changed, and each card or mix this adds to it or starts now. */
function queue(view: View, action: Extract<Action, { kind: "set_queue" }>): unknown {
  const rows = view.queued.map(entryOf), had = new Set(rows.map((r) => JSON.stringify(r)));
  const acted = action.queue.filter((e, at) => (action.tapped && at === 0) || !had.has(JSON.stringify(e)));
  return all([rows, ...acted.map((e) => (e.kind === "mix" ? mix(view, e.mix) : card(view, e.card)))]);
}
