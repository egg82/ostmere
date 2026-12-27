// The phone's strip says what is being done (SC78). Under a stopped mix a tapped job is that, and the stop text stands at the top
// already. A mix's everyday job has no end: its fill says that the hands are on it, and the strip names it.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { UNITS_PER_ITEM } from "../../../../src/reset/shell/amounts";
import { UPRIGHT } from "../../../../src/ui/layout";
import { page, payload, type Page } from "../../page";

type Card = Wire["Card"];
const base = payload<Wire["Shown"]>("first_day").view;
const [one, two] = base.cards as [Card, Card];
const retired = { id: "gone", name: "Old", heir: { id: "z", name: "Better" } };
const SAID = "Old is over, so this mix has stopped. Better takes its place.";
const main = { mix: "m", name: "Main", parts: [{ kind: "card" as const, card: two.card, share: 10_000, name: two.name, finished: false }], retired: null };
const stopped = { ...main, retired };
const day = { ...base.days[0]!, active: "m", running: "m" };
/** Half way to the next one, so slowly that the test takes none of it. */
const half = { since: base.at, value: UNITS_PER_ITEM / 2, rate: 1, limit: null };
const every: Card = { ...two, group: "every_day", ready_at: null, progress: null, work: 20, fill: half };

const up = async (change: Partial<Wire["View"]>): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes: [main], days: [day], cards: [one, every], queued: [], queued_on: null, ...change } });
});
const strip = (p: Page): unknown[] => [p.root.querySelector(".th-job")!.textContent, `${Math.round(parseFloat(p.root.querySelector(".th-bar")!.children[0]!.style.width!))}%`,
  p.root.querySelector(".th-mix")!.classList.contains("stopped")];

// a mix of everyday jobs alone: the one that fills, with how far it has come
assert.deepEqual(strip(await up({})), [two.name, "50%", false]);
// nobody is on it
assert.equal(strip(await up({ cards: [one, { ...every, fill: { ...half, rate: 0 } }] }))[0], "Your day");
// a stopped mix has no hands on its jobs, though somebody else may
assert.deepEqual(strip(await up({ mixes: [stopped] })), [SAID, "0%", true]);
// a tapped job under a stopped mix is what is being done
const tapped: Card = { ...one, work: 40, ready_at: base.at + 10, progress: { since: base.at, done_ms: 30000, gain_ms: 1000, whole_ms: 40000 } };
assert.deepEqual(strip(await up({ mixes: [stopped], days: [{ ...day, job: one.card }], cards: [tapped, every] })), [one.name, "75%", true]);
