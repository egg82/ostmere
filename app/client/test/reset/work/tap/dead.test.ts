// No row is dead (SC23): every one is a button, and a tap on one that can't start opens it, as its dots do, and asks for nothing.
import assert from "node:assert/strict";
import { at, price, row, sheet, tap, up, type Card, type View } from "../tiles";

const busy: Card["blocked"] = { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
const short: Partial<Card> = { price: [price("roots", 3, 0)] };
const tapped = { kind: "tap" as const, held: null, name: "card", times: 1, before_rules: false, after: null, lacks: [], all_day: false, answered: false };
/** None of these can be started by a tap. */
const CASES: [string, Partial<Card>][] = [
  ["short, and nothing starts it", { ...short, one_tap: null }],
  ["short after the opening, where a send would be taken", short],
  ["short, and a run would be taken", { ...short, queue_as: "run", one_tap: null }],
  ["the mix's own job that waits", { queue_as: "run", one_tap: null, blocked: busy, progress: { since: 0, done_ms: 5, gain_ms: 0, whole_ms: 10 } }],
  ["under way by itself", { group: "under_way", ready_at: 9e9, one_tap: null }],
  ["waiting in Next", {}],
  ["the goal's card", { group: "goal", in_sight: true, paragraphs: ["One side waits."], links: [], mixable: false, queue_as: null, one_tap: null }],
];
const view: Partial<View> = { queued: [{ ...tapped, card: "x5" }] };
const p = await up(at(CASES.map(([, card]) => card), view));

for (const [n, [what]] of CASES.entries()) {
  const id = `x${n}`, button = row(p, id).querySelector(".card-tap")!;
  assert.deepEqual([button.disabled, button.getAttribute("aria-disabled"), button.getAttribute("role"), button.getAttribute("tabindex") === "-1"], [false, null, null, false], `${what}: a button`);
  await tap(p, id);
  assert.equal(row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded"), "true", `${what}: it opens`);
  sheet(p, id).close();
}
assert.deepEqual(p.server.asked, [], "and none asks for anything");

// short of a store it opens with what is short, and asks for no share (775)
await tap(p, "x1");
assert.equal(sheet(p, "x1").querySelectorAll(".price-row.short").length, 1);
assert.equal(sheet(p, "x1").querySelector(".card-ask")!.hidden, true);
