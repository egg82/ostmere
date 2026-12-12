// A countdown is a promise the engine must not contradict (#941): a card waiting on a store draws no ready time, and
// offers no When ready, where the store keeps running out first. Either the forecast empties the store by ready_at, or
// the store's line is starved by a drain paused on it that resumes below the need (LedgerLine.paused). In its place
// the foot says so in words, never a time. The controls: an emptying after ready_at, a paused drain resuming at or
// above the need, and one the supply covers (the line not starved) keep the engine's time.
import { install } from "../../fake-dom";
import { fixtureContent, Q } from "../../../fixtures/content";
import { fixtureStep } from "../../../fixtures/steps";
import type { Card, LedgerLine, View } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";
import { UI } from "../../../src/game/page/text";
import { Keeps } from "../../../src/game/account/keeps";
import { canQueue } from "../../../src/game/mixes/queue";
import { Screen } from "../../../src/ui/screen";

install();
Object.assign(globalThis, { ResizeObserver: class { observe(): void { /* no layout here */ } } });

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const catalog = new Catalog(fixtureContent);
const AT = 100;
const still = (v = 0) => ({ start: AT, start_value: v, rate: 0, limit: null });
/** The lean-to, 2 of 10 stone, the engine's ready time 52 s on under the rates now. */
const lean: Card = {
  card: "lean_to", completions: 0, cap: 1, bar: still(), bar_total: 20, by: null, completes_at: null, share_bp: 0, run: null, cuts_in: false, spent_store: null, full_store: null, held_by: null, gained: [], crew: null, tap_s: 20, speed: 1,
  blocker: { condition: { kind: "at_least", watched: { kind: "store_value", store: "stone" }, value: 10 * Q, release: 10 * Q, value_of_cap: false, release_of_cap: false }, ready_at: AT + 52 },
  needs: [{ store: "stone", quantity: 10 * Q, segment: still(2 * Q), gate: null, makers: [], spent: false, resume: false }],
};
/** Stone refilling at 2 of 40 while "tend" waits on it, paused dry until `resume` items. */
const stone = (over: Partial<LedgerLine> = {}): LedgerLine => ({
  store: "stone", segment: { start: AT, start_value: 2 * Q, rate: 1, limit: 40 * Q }, net_per_hour: 128, contributions: [],
  empties_at: null, fills_at: null, falling: false, covered: true, starved: false, cap: 40 * Q, paused: [], ...over,
});
const paused = (resume: number) => ({ resumes_at: resume * Q, paused: [{ runner: "tend", per_hour: -2540, resume_at: resume * Q }] });
const ended = fixtureStep("restoffer", AT);
const viewOf = (line: LedgerLine, empties: { store: string; at: number }[] = []): View => ({
  ...ended.view, cards: [...ended.view.cards, lean], orders: [], orders_on: [],
  ledger: [...ended.view.ledger.filter((l) => l.store !== "stone"), line],
  forecast: { horizon_at: AT + 3600, level_ups: [], tops_out: [], fills: [], empties },
});

function foot(view: View): string {
  const screen = new Screen(catalog, () => undefined, () => Promise.resolve(null), new Keeps());
  document.body.replaceChildren(screen.root);
  screen.show({ ...ended, view });
  screen.tick(AT);
  const title = catalog.label(catalog.cards.get("lean_to")?.label_key);
  const node = [...screen.root.querySelectorAll(".card")].find((n) => n.querySelector(".card-title")?.textContent === title);
  return node?.querySelector(".card-foot")?.textContent ?? "(no card)";
}
const countdown = catalog.text.fill(UI.opensIn, { d: catalog.format.duration(52) });
const runsOut = catalog.text.fill(UI.runsOut, { store: catalog.storeLabel("stone") });
const tapTime = catalog.format.duration(20);

// The forecast empties stone 30 s on, before the 52 s ready_at: the visit 446 shape.
const emptied = viewOf(stone(), [{ store: "stone", at: AT + 30 }]);
expect("the forecast empties it first: the words, not a time", foot(emptied), runsOut);
expect("which is neither the countdown nor the tap time", [runsOut === countdown, runsOut === tapTime], [false, false]);
expect("the forecast empties it first: no When ready", canQueue(catalog, emptied, lean), false);
const later = viewOf(stone(), [{ store: "stone", at: AT + 90 }]);
expect("control, an emptying after ready_at: the countdown", foot(later), countdown);
expect("control, an emptying after ready_at: When ready", canQueue(catalog, later, lean), true);

// A drain paused dry on stone resumes at 6, under the need of 10, and the line is starved: it runs dry again first.
const under = viewOf(stone({ starved: true, ...paused(6) }));
expect("a starved line's paused drain resumes under the need: the words", foot(under), runsOut);
expect("a starved line's paused drain resumes under the need: no When ready", canQueue(catalog, under, lean), false);
expect("control, it resumes at or above the need: the countdown", foot(viewOf(stone({ starved: true, ...paused(10) }))), countdown);
expect("control, the supply covers it (not starved): the countdown", foot(viewOf(stone(paused(6)))), countdown);
expect("control, nothing paused, nothing emptied: the countdown", foot(viewOf(stone())), countdown);
console.log("runsout ok");
