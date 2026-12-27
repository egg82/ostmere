// A row that looked raised as the finger went down: it starts if it still can. If other work took the hands in between, it is put in
// Next, where the row says so. The row stays pressed until the answer is there (SC23).
import assert from "node:assert/strict";
import type { Reply } from "../../../../src/reset/shell/server";
import { FakeEvent } from "../../../fake-dom";
import { wait, type Page } from "../../page";
import { at, row, send, tap, up, type Card, type View } from "../tiles";

const refused = (why: "busy" | "short"): Reply => ({ kind: "refused", why, blocked: null, cannot_go: [], view: null });
const held: Partial<Card> = { one_tap: null, may_queue: true, opens_at: 60, blocked: { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null } };
const line = { queue_as: "run", one_tap: null } as const;
const run = (card: string): View["queued"][number] => ({ kind: "run", times: 1, before_rules: false, after_job: null, card, name: card, left_s: null, work: 5, done_work: 0, held: null, kept_stores: [], lacks: [] });
const entry: View["queued"][number] = { kind: "tap", card: "x0", name: "card 0", times: 1, before_rules: false, after_job: null, held: null, kept_stores: [], lacks: [], load_on: false, all_day: false, answered: false };
const down = (p: Page): void => { row(p, "x0").querySelector(".card-tap")!.dispatchEvent(new FakeEvent("pointerdown")); };
const sent = (p: Page): unknown[] => p.server.asked.map((a) => a.action);

/** The first thing asked is refused with `why`, and the next brings `then`. */
async function late(card: Partial<Card>, why: "busy" | "short", then: View): Promise<Page> {
  const p = await up(at([card, line], { queued: [run("x1")], queued_on: 0 })), { act } = p.server;
  let first = true;
  p.server.act = async (asked) => {
    const got = await act.call(p.server, asked);
    if (!first) return { kind: "view", view: then };
    first = false;
    return got.kind === "view" ? refused(why) : got;
  };
  return p;
}

for (const [card, start, waits] of [
  [{}, { kind: "send", card: "x0", person_ids: [] }, { kind: "tap", card: "x0", times: 1, before_rules: false }],
  [line, { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: "x0" }, { kind: "run", times: 1, before_rules: false, card: "x1" }], tapped: true }, { kind: "run", times: 1, before_rules: false, card: "x0" }],
] as const) {
  const mine = "queue_as" in card ? run("x0") : entry;
  const p = await late(card, "busy", at([{ ...card, ...held, in_next: 1 }, line], { queued: [run("x1"), mine], queued_on: 0 }));
  await tap(p, "x0");
  assert.deepEqual(sent(p), [start, { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: "x1" }, waits], tapped: false }]);
  const way = row(p, "x0").querySelector(".card-queue")!;
  assert.deepEqual([way.getAttribute("title"), row(p, "x0").classList.contains("ready")], ["Next ×1", false]);
  assert.equal(row(p, "x0").querySelector(".refused")!.textContent, "", "its place is all it says");
  way.click();
  await wait(5);
  assert.deepEqual(sent(p).at(-1), { kind: "set_queue", queue: [{ kind: "run", times: 1, card: "x1", before_rules: false }, { ...waits, times: 2 }], tapped: false }, "a press adds one more");
}

// short by then: nothing waits in Next, and the row says why
let p = await late({}, "short", at([{}]));
await tap(p, "x0");
assert.equal(sent(p).length, 1);

// raised as the finger went down, flat as it came up: the view that came is drawn after the press, so it is asked for all the same. A row that was flat all along is no button.
p = await up(at([{}]));
down(p);
send(p, at([held]));
await tap(p, "x0");
assert.deepEqual(sent(p), [{ kind: "send", card: "x0", person_ids: [] }]);
p = await up(at([held]));
down(p);
await tap(p, "x0");
assert.deepEqual(sent(p), []);

// it looks pressed from the finger to the answer
p = await up(at([{}]));
let answer = (): void => undefined;
p.server.act = async () => { await new Promise<void>((go) => { answer = go; }); return { kind: "view", view: at([{}]) }; };
await tap(p, "x0");
assert.ok(row(p, "x0").classList.contains("pressed"));
answer();
await wait();
assert.ok(!row(p, "x0").classList.contains("pressed"));
