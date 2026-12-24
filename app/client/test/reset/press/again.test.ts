// An action that puts one card or mix into the list, pressed while another is on its way: at its turn the list is made again
// from the view held then, if that card or mix reads the same there, so the second is taken and has what the first did.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { Actions, type Action } from "../../../src/reset/shell/actions";
import { Held } from "../../../src/reset/shell/held";
import type { Reply, Server } from "../../../src/reset/shell/server";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, until, wait } from "../page";

type View = Wire["View"];
type Card = Wire["Card"];
type SetQueue = Extract<Action, { kind: "set_queue" }>;
type Entry = SetQueue["queue"][number];

const toRow = (e: Entry): View["queued"][number] => (e.kind === "tap" ? { ...e, name: "n" }
  : e.kind === "run" ? { ...e, name: "n", done_work: 0, work: 100 }
    : { ...e, name: "n", until: { ...e.until, name: "n" } as never });

/** The view as the server has it after this action, and what else the test says changed with it. */
function applied(view: View, action: Action, also: (v: View) => void): View {
  const next = structuredClone(view);
  if (action.kind === "set_queue") next.queued = action.queue.map(toRow);
  next.actions += 1;
  also(next);
  return next;
}

const base = structuredClone(payload<Wire["Shown"]>("place/hard").view);
const [a, b, c] = base.cards as [Card, Card, Card];
Object.assign(a, { queue_as: "tap", stage: 1 });
Object.assign(b, { queue_as: "run", blocked: null });
Object.assign(c, { queue_as: "run", blocked: null });
base.queued = [{ kind: "run", card: "old", name: "n", done_work: 0, work: 100 }];
base.mixes = [{ mix: "m1", name: "n", retired: null, parts: [] }];

const run = (card: string): Entry => ({ kind: "run", card });
const old = run("old");
const list = (...rows: Entry[]): SetQueue => ({ kind: "set_queue", queue: rows, tapped: false });
const until1 = { kind: "store", store: "s01", level_units: 100 } as const;

// each press as the page makes it from the view it is on: the action, and what was meant by it
type Press = [Action, ({ card: string; put: "now" | "last" } | { mix: string; until: typeof until1 })?];
const now = (card: string): Press => [{ kind: "set_queue", queue: [run(card), old], tapped: true }, { card, put: "now" }];
const last: Press = [list(old, { kind: "tap", card: a.card, until_stages: 1 }), { card: a.card, put: "last" }];
const plan: Press = [list(old, { kind: "mix", mix: "m1", until: until1 }), { mix: "m1", until: until1 }];

/** The list the server ends with, and why each press wasn't taken. */
async function pressed(presses: Press[], also: (v: View) => void = () => undefined): Promise<{ queue: Entry[]; refused: boolean[] }> {
  const held = new Held();
  let view: View = structuredClone(base), queue: Entry[] = [];
  held.take({ kind: "view", view });
  const server: Pick<Server, "act"> = {
    act: ({ after, action }): Promise<Reply> => {
      if (after !== view.actions) return Promise.resolve({ kind: "refused", why: "stale", blocked: null, cannot_go: [], view });
      if (action.kind === "set_queue") queue = action.queue;
      view = applied(view, action, also);
      return Promise.resolve({ kind: "view", view });
    },
  };
  const actions = new Actions(server as Server, held);
  const got = await Promise.all(presses.map(([action, meant]) => actions.act(action, meant)));
  return { queue, refused: got.map((r) => r !== null) };
}
const both = [false, false], second = [false, true];

assert.deepEqual(await pressed([now(b.card), now(c.card)]), { queue: [run(c.card), run(b.card), old], refused: both },
  "two Starts: both are there, in the order two unhurried presses give");
assert.deepEqual(await pressed([now(b.card), last]), { queue: [run(b.card), old, { kind: "tap", card: a.card, until_stages: 1 }], refused: both }, "an add after a start");
assert.deepEqual(await pressed([now(b.card), plan]), { queue: [run(b.card), old, { kind: "mix", mix: "m1", until: until1 }], refused: both }, "a planned mix after a start");
assert.deepEqual(await pressed([now(b.card), now(c.card)], (v) => { v.cards[2]!.stage += 1; }), { queue: [run(b.card), old], refused: second }, "the card changed in between");
assert.deepEqual(await pressed([now(b.card), plan], (v) => { v.mixes[0]!.name = "other"; }), { queue: [run(b.card), old], refused: second }, "the mix changed in between");
assert.deepEqual(await pressed([now(b.card), now(b.card)]), { queue: [run(b.card), old], refused: second }, "the same Start twice is one");
// moving a row and taking one out are about the list as it was seen
assert.deepEqual(await pressed([now(b.card), [list(old)]]), { queue: [run(b.card), old], refused: second }, "a row taken out behind another action");
assert.deepEqual(await pressed([now(b.card), [list()]]), { queue: [run(b.card), old], refused: second });

// the page: the four buttons that add, each pressed while another Start is still on its way
const first = payload<Wire["Shown"]>("first_day").view;
const could = (v: View): View => ({
  ...v, queued: [], mixes: [{ mix: "m1", name: "Weekdays", retired: null, parts: [] }],
  cards: v.cards.map((x) => ({ ...x, queue_as: x.card === "c02" ? "tap" as const : "run" as const, opens_at: x.card === "c02" ? v.at + 100 : null, one_tap: null, blocked: null, settings: [] })),
});
let view = could(first), answer: () => void = () => undefined;
const gate = new Promise<void>((done) => { answer = done; });
const p = await page(["first_day"], (s) => {
  const { open } = s;
  Object.assign(s, {
    open: async () => changed(await open.call(s), could),
    preview: () => Promise.resolve({ ...payload<Wire["Preview"]>("preview"), goals: [{ until: { ...until1, name: "n" }, lands_at: first.at + 100 }] }),
    act: async ({ after, action }: Wire["ActRequest"]): Promise<Reply> => {
      await gate;
      if (after !== view.actions) return { kind: "refused", why: "stale", blocked: null, cannot_go: [], view };
      view = applied(view, action, () => undefined);
      return { kind: "view", view };
    },
  });
});
const row = (id: string): FakeEl => p.root.querySelectorAll(".card-head").find((h) => h.dataset["card"] === id)!.closest(".work-card")!;
const press = async (node: FakeEl): Promise<void> => { node.click(); await wait(5); };
await press(row("c03").querySelector(".card-go")!);
await press(row("c02").querySelector(".card-queue")!);
await press(row("c01").querySelector(".card-go")!);
await press(row("c04").querySelector(".card-head")!);
await press(row("c04").querySelector(".card-tap .main-button")!);
await press(p.root.querySelector(".plan-open")!);
await press(p.root.querySelector(".plan-mix")!);
await press(p.root.querySelector(".plan-goal")!);
answer();
await until(() => view.actions === first.actions + 5);
assert.deepEqual(view.queued.map((r) => (r.kind === "mix" ? r.mix : r.card)), ["c04", "c01", "c03", "c02", "m1"], "all are in the list, once each");
