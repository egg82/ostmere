// What can be tapped stays the same node, with the focus it had, when the page is drawn again: with the same view, and with one
// whose clock has moved (SC22).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openSheetOf, page, payload, wait, type Page } from "../page";

type Shown = Wire["Shown"];
type View = Wire["View"];

const hard = payload<Shown>("place/hard").view, mapped = payload<Shown>("places").view, asked = payload<Shown>("questions").view;
const link = (id: string, words: string) => ({ to: "place" as const, id, words });
const stage = hard.cards.find((c) => c.stages.length > 0)!.stages[0]!;
const q1 = asked.questions[0]!, mine = asked.changeable[0]!;
const view: View = {
  ...hard,
  screens: [...hard.screens, ...mapped.screens.filter((s) => !hard.screens.some((h) => h.screen === s.screen))],
  cards: hard.cards.map((c) => (c.card !== "c03" ? c : { ...c, in_sight: true, paragraphs: ["Ask at the quay first."], links: [link("l2", "the quay")],
    stages: [{ ...stage, stage: 1, done: false }, { ...stage, stage: 2, done: false }], stage: 1 })),
  needs: mapped.needs.map((n, i) => ({ ...n, place: `l${i + 1}` })),
  roads: mapped.roads.map((r) => ({ ...r, settings: payload<Shown>("map/road").view.roads[0]!.settings })),
  goal: { ...hard.goal!, leads: { to: "place", id: "l1" } },
  questions: [q1, ...asked.questions.slice(1)],
  changeable: [{ ...mine, question: "q4", place: "town", person: null }, { ...mine, question: "q5", place: "l1", person: null },
    { ...mine, question: "q6", place: "l1", person: "p01" }, { ...mine, question: "q7", place: "town", person: "p05" }],
};
/** The same an hour on: what is held has moved, and with it what things cost and what is short. */
const later = (v: View): View => ({
  ...v, at: v.at + 3600,
  cards: v.cards.map((c) => ({ ...c, price: c.price.map((p) => ({ ...p, have_units: p.have_units === null ? null : p.have_units + 3_600_000 })) })),
  needs: v.needs.map((n) => ({ ...n, arrived_units: n.arrived_units + 3_600_000 })),
  changeable: v.changeable.map((c) => ({ ...c, answers: c.answers.map((a) => ({ ...a, cost: a.cost.map((p) => ({ ...p, have_units: (p.have_units ?? 0) + 3_600_000 })) })) })),
  questions: v.questions.map((q) => ({ ...q, answers: q.answers.map((a) => ({ ...a, cost: a.cost.map((p) => ({ ...p, have_units: (p.have_units ?? 0) + 3_600_000 })) })) })),
});

let clock = view.at;
let p: Page;
const one = (sel: string, at: FakeEl = p.root): FakeEl => { const n = at.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const press = async (sel: string, at?: FakeEl): Promise<void> => { one(sel, at).click(); await wait(10); };
const open = async (): Promise<void> => {
  clock = view.at;
  p = await page(["place/hard"], (s) => { s.open = () => Promise.resolve({ ...payload<Shown>("place/hard"), view }); }, () => clock);
};
const draw = async (next: View): Promise<void> => {
  clock = next.at;
  p.held.take({ ...payload<Shown>("place/hard"), view: next });
  await wait(5);
};

const checked: string[] = [], lost: string[] = [];
/** Each of `sel` under `at`, focused in turn and drawn over. */
async function stays(place: string, sel: string, at: () => FakeEl = () => p.root, base: View = view): Promise<void> {
  checked.push(`${place} ${sel}`);
  const count = at().querySelectorAll(sel).length;
  if (count === 0) { lost.push(`${place}: nothing is ${sel}`); return; }
  for (const [how, next] of [["again", structuredClone(base)], ["later", later(base)]] as const) {
    await draw(structuredClone(base));
    for (let i = 0; i < count; i++) {
      const node = at().querySelectorAll(sel)[i]!;
      node.focus();
      await draw(structuredClone(next));
      if (at().querySelectorAll(sel)[i] !== node) lost.push(`${place} ${sel} ${how}: another node`);
      else if (fakeDocument.activeElement !== node) lost.push(`${place} ${sel} ${how}: not focused`);
      else continue;
      break;
    }
  }
  await draw(structuredClone(base));
}

// the tile and the card's sheet
await open();
await stays("tile", ".work-card .way");
await press('.card-more[data-card="c03"]');
for (const sel of [".card-words .way", ".stages .way", ".on-it .way", ".sheet-at .way"]) await stays("sheet", sel, () => openSheetOf(p));

// the goal's way, a button of its own once the line is too long
await open();
Object.assign(one(".goal-text"), { scrollWidth: 900, clientWidth: 300 });
await draw(structuredClone(view));
await press(".goal-line");
await stays("goal", ".goal-way");

// the map's pages
await open();
await press('.tab[data-tab="map"]');
await press(".to-rim");
await stays("rim", ".rim-bar .way");
await open();
await press('.tab[data-tab="map"]');
await press(".road-row");
await stays("road", ".road-page .choice");
await open();
await press('.tab[data-tab="map"]');
await press('.place-row[data-place="l1"]');
await stays("place", ".decided_here .decided-top");
await stays("place people", ".place-people .decided-top");

await open();
await press('.tab[data-tab="town"]');
await stays("town people", ".townsfolk .decided-top");

// the questions: on Tasks, in the list, and their own pages
await open();
await stays("tasks", ".newest .question-row");
await stays("tasks", ".newest .all-waiting");
await press(".all-waiting");
await stays("waiting", ".waiting-screen .question-row");
await press(".waiting-screen .question-row");
await stays("question", ".question-screen .asks .way");
await stays("question", ".question-screen .pick");
await open();
await press('.tab[data-tab="town"]');
await press(".decided_here .decided-top");
await press(".decided_here .changeable .quiet-button");
await stays("change", ".question-screen .pick");

// what was given, or has gone, has a cross
await open();
await press(".newest .question-row");
const gone = { ...view, questions: view.questions.slice(0, -1) };
await draw(gone);
await stays("tasks, a question gone", ".newest .given button", undefined, gone);
await press(".all-waiting");
await stays("waiting, a question gone", ".waiting-screen .given button", undefined, gone);

// the next mix: its buttons, whose times move
const first = payload<Shown>("first_day").view;
const planned: View = { ...first, queued: [], queued_on: null, mixes: ["m1", "m2"].map((mix) => ({ mix, name: mix, retired: null, parts: [{ kind: "card" as const, card: "c01", share: 5000, name: null, finished: false }] })) };
const paint = { store: "s01", name: "red paint" };
const goals: Wire["Preview"]["goals"] = [{ until: { kind: "store", ...paint, level_units: 144_000_000 }, lands_at: first.at + 18_000 },
  { until: { kind: "share", ...paint, share: 5000 }, lands_at: first.at + 21_600 }];
clock = first.at;
p = await page(["first_day"], (s) => { s.preview = () => Promise.resolve({ ...payload<Wire["Preview"]>("preview"), goals }); }, () => clock);
await draw(planned);
await press(".th-edit");
await press(".plan-open");
await stays("plan", ".plan-mix", undefined, planned);
await press(".plan-mix");
for (const sel of [".plan-goal", ".plan-share", ".plan-close"]) await stays("plan", sel, undefined, planned);

assert.ok(checked.length > 0, "no place was looked at");
assert.deepEqual(lost, []);
