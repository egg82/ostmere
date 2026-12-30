// The view as the page can know it once an action is done, before the server has answered: only what follows from the action itself.
// Never a store, a price, what comes of it, or a line. Where nothing can be known it is the view as it is.
import { UNITS_PER_ITEM } from "../../amounts";
import type { Action } from "../../actions";
import type { View } from "../../screen";
import { deleted, runs } from "./mixes";
import { queued, tapped } from "./queue";

/** `now`: the story's clock as it was asked, from which a bar begins. */
export function expected(view: View, action: Action, now: number): View {
  switch (action.kind) {
    case "send": return sent(view, action, now);
    case "set_queue": return queued(view, action, now);
    case "run_mix": return runs(view, action.owner, action.mix);
    case "delete_mix": return deleted(view, action.mix);
    case "answer": return answered(view, action.question, action.answer);
    case "set_party_rule": return { ...view, party_order: { who: action.who, twice: action.twice, me: action.me } };
    case "order_job": return card(view, action.card, (c) => ({ ...c, job_order: action.stands ? "stands" : c.least > 0 ? "pick" : "open" }));
    case "change_setting": return card(view, action.card, (c) => ({ ...c, settings: c.settings.map((s) => (s.setting === action.setting ? { ...s, option: action.option } : s)) }));
    case "feed_store": return { ...view, stores: view.stores.map((s) => (s.store !== action.store ? s
      : { ...s, drains: [...s.drains].sort((a, b) => action.order.indexOf(a.id) - action.order.indexOf(b.id)) })) };
    default: return view;   // set_rules is drawn by mixes/rules/ahead.ts, and a save by its editor, whose draft it is; of the rest only the server knows what follows
  }
}

type Card = View["cards"][number];
const card = (view: View, id: string, to: (c: Card) => Card): View => ({ ...view, cards: view.cards.map((c) => (c.card === id ? to(c) : c)) });

/** A party goes by what the server makes of it, and so does a job whose share starts it. */
function sent(view: View, { card: id, person_ids }: Extract<Action, { kind: "send" }>, now: number): View {
  const one = view.cards.find((c) => c.card === id);
  if (!one || person_ids.length > 0) return view;
  if (one.queue_as === "tap" || one.queue_as === "run") return tapped(view, one, now);
  if (one.queue_as !== "load" || one.fill || one.one_tap !== "start" || !one.tap_takes) return view;
  const takes = one.tap_takes;
  return card(view, id, (c) => ({ ...c, one_tap: null, tap_takes: null, ready_at: now + takes, fill: { since: now, value: 0, rate: Math.ceil(UNITS_PER_ITEM / takes), limit: null } }));
}

const answered = (view: View, question: string, answer: string): View => ({
  ...view, questions: view.questions.filter((q) => q.question !== question),
  changeable: view.changeable.map((q) => (q.question !== question ? q : { ...q, answers: q.answers.map((a) => ({ ...a, stands: a.answer === answer })) })),
});
