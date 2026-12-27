// While a rule has the hands a tap of a tile is sent as a tap, and the server gives it the one place before the rules. "Add to Next"
// beside it only ever adds to the list, the button in the opened card too (914).
import assert from "node:assert/strict";
import { wait } from "../../page";
import type { Wire } from "../../../../src/api/reset";
import { payload } from "../../page";
import { at, row, send, sheet, tap, up, type Card, type View } from "../tiles";

const busy: Partial<Card> = { one_tap: null, may_queue: true, blocked: { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null } };
const cards: Partial<Card>[] = [{ ...busy, queue_as: "tap" }, { ...busy, queue_as: "run" }, { ...busy, queue_as: "tap" }];
const day = { ...payload<Wire["Shown"]>("thirty_cards").view.days[0]!, job: "x0", rule_on: 0 };
const ruled: View = at(cards, { days: [day] });
const p = await up(ruled);
const sent = (): unknown[] => p.server.asked.splice(0).map((a) => a.action);
const press = async (id: string, on = ".card-tap"): Promise<unknown[]> => {
  send(p, ruled);
  await tap(p, id, on);
  return sent();
};
const run = (card: string) => ({ kind: "run", card, times: 1, before_rules: false });

assert.deepEqual(await press("x1"), [{ kind: "set_queue", queue: [run("x1")], tapped: true }], "a line goes in front, as a tap");
assert.deepEqual(await press("x2"), [{ kind: "send", card: "x2", person_ids: [] }], "a build is sent");
assert.deepEqual(await press("x0"), [{ kind: "send", card: "x0", person_ids: [] }], "the rule's own job too");

assert.deepEqual(await press("x1", ".card-queue"), [{ kind: "set_queue", queue: [run("x1")], tapped: false }]);
assert.deepEqual(await press("x2", ".card-queue"), [{ kind: "set_queue", queue: [{ kind: "tap", card: "x2", times: 1, before_rules: false }], tapped: false }]);

send(p, ruled);
await tap(p, "x1", ".card-more");
sheet(p, "x1").querySelector(".card-start button")!.click();
await wait();
assert.deepEqual(sent(), [{ kind: "set_queue", queue: [run("x1")], tapped: false }], "the opened card's button says Add to Next");

// with the player's own job under way there is no place to take: one more of the list
send(p, at(cards, { days: [{ ...day, rule_on: null }] }));
await tap(p, "x1");
assert.deepEqual(sent(), [{ kind: "set_queue", queue: [run("x1")], tapped: false }]);
