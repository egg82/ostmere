// A tap is always one more of that job (SC23): at once where the hands are free or only the mix has them, else into Next. So is each
// press of "Add to Next", which stays on the tile and says how many are in it.
import assert from "node:assert/strict";
import { wait } from "../../page";
import { at, row, send, tap, up, type Card, type View } from "../tiles";

const busy: Partial<Card> = { one_tap: null, may_queue: true, blocked: { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null } };
const season: Partial<Card> = { one_tap: null, blocked: { reason: "winter", unmet: [], halves: [], short: [], waits_for: ["day"], unfelt: null } };
const mine = (card: string, times: number, before_rules = false): View["queued"][number] => ({ kind: "run", card, name: card, times, before_rules, after_job: null, held: null, kept_stores: [], lacks: [], left_s: null, work: 5, done_work: 0 });
const line = { queue_as: "run" } as const;
const cards: Partial<Card>[] = [{ ...line, one_tap: null, blocked: busy.blocked!, in_next: 1 }, line, { ...busy, ...line }, { ...season, ...line }];
/** x0 has the hands. */
const running = at(cards, { queued: [mine("x0", 1)], queued_on: 0 });
const p = await up(running);
/** A server that counts: each list that it takes is the next view, with the tiles' numbers. */
let view = running;
const act = p.server.act.bind(p.server);
p.server.act = async (asked) => {
  await act(asked);
  if (asked.action.kind === "set_queue") {
    const queued = asked.action.queue.map((e) => mine(e.kind === "mix" ? "" : e.card, e.kind === "mix" ? 1 : e.times));
    view = { ...view, queued, cards: view.cards.map((c) => ({ ...c, in_next: queued.reduce((n, q) => n + (q.kind !== "mix" && q.card === c.card ? q.times : 0), 0) })) };
  }
  return { kind: "view", view };
};
const sent = (): unknown[] => p.server.asked.splice(0).map((a) => (a.action.kind === "set_queue" ? a.action.queue.map((e) => (e.kind === "mix" ? "mix" : `${e.card}*${e.times}`)).join(" ") : a.action.kind));
const way = (id: string) => row(p, id).querySelector(".card-queue")!;
const opened = (id: string): string | null => row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded");

// the running tile: a tap adds one more, and only the mark opens it
await tap(p, "x0");
assert.deepEqual(sent(), ["x0*2"]);
assert.equal(opened("x0"), "false");
assert.equal(way("x0").getAttribute("title"), "Next ×1");

// two presses before the first is answered are two more, on the tile and on the button
row(p, "x0").querySelector(".card-tap")!.click();
row(p, "x0").querySelector(".card-tap")!.click();
await wait();
assert.deepEqual(sent(), ["x0*3", "x0*4"]);
way("x2").click();
way("x2").click();
row(p, "x1").querySelector(".card-queue")!.click();
await wait();
assert.deepEqual(sent().at(-1), "x0*4 x2*2 x1*1", "none lost, and in the order of the presses");

// the button: on every tile that can start or waits for the hands, and on none that wants a season
assert.deepEqual(["x0", "x1", "x2", "x3"].map((id) => !way(id).hidden), [true, true, true, false]);
assert.deepEqual([way("x1").getAttribute("title"), way("x2").getAttribute("title"), way("x2").getAttribute("aria-pressed")], ["Next ×1", "Next ×2", null]);
send(p, view = at(cards.map((c) => ({ ...c, in_next: 0 }))));
assert.deepEqual([way("x1").getAttribute("title"), way("x1").hidden], ["Add to Next", false]);

// the one tap before the rules is never added to: a press of the button is an entry of its own, after them (914)
send(p, view = at(cards, { queued: [mine("x0", 1), mine("x2", 1, true)], queued_on: null }));
sent();
way("x2").click();
await wait();
assert.deepEqual(sent(), ["x0*1 x2*1 x2*1"]);

// one that can't start opens, as before
await tap(p, "x3");
assert.deepEqual([sent(), opened("x3")], [[], "true"]);
