// The row of a job in a mix that can't run is dimmed and says why in the tile's words (907 b), and its part of every bar keeps the job's colour, faded (919): the empty track is idle time's alone.
import assert from "node:assert/strict";
import { changed, page, wait } from "../../page";
import type { View } from "../rules";
import { all, press } from "../editor/helpers";

const block = (short: unknown[], reason: string | null = null) => ({ reason, unmet: [], halves: [], short, waits_for: [], unfelt: null });
const PLANKS = [{ store: "planks", name: "planks", one: null, units: 3 * 3_600_000 }];

type Card = View["cards"][number];
const still = (c: Card): Card => ({ ...c, ready_at: null, back_at: null, out: [], nobody_on: true });

const open = async (change: (v: View, card: string) => View) => {
  const p = await page(["mixes/small"], (server) => {
    const sent = server.open.bind(server);
    server.open = async () => changed(await sent(), (v): View => change(v, (v.mixes[0]!.parts.find((x) => x.kind === "card") as { card: string }).card));
  });
  const head = all(p, ".th-split .faded").length;
  press(all(p, ".th-edit")[0]!);
  await wait(20);
  return { p, head };
};

async function check(change: (v: View, card: string) => View, said: string): Promise<void> {
  const { p, head } = await open(change);
  const rows = all(p, ".mix-rows .mt.waits");
  assert.equal(rows.length, 1, all(p, ".mix-rows .mt").map((n) => `${n.className} ${n.textContent}`).join("|"));
  assert.ok(rows[0]!.textContent.includes(said), rows[0]!.textContent);
  faded(p);
  assert.equal(head, 1);
}

/** One part is faded in the editor, in its own colour, and no part anywhere is drawn as empty. */
function faded(p: Awaited<ReturnType<typeof open>>["p"]): void {
  assert.deepEqual(all(p, ".mix-seg.faded").map((n) => /\bhue-\d\b/.test(n.className)), [true]);
  assert.equal(all(p, ".mix-seg.empty, .th-split > .empty, .tq-bar > .empty, .mix-split > .empty").length, 0);
}

const only = (v: View, card: string, more: Partial<Card>): View => ({ ...v, cards: v.cards.map((c) => (c.card === card ? { ...still(c), ...more } : c)) });
const told = (v: View, card: string, blocked: unknown): View => ({ ...v, days: [{ ...v.days[0]!, line_waits: [{ card, blocked }] as View["days"][number]["line_waits"] }, ...v.days.slice(1)] });

await check((v, card) => told(v, card, block(PLANKS)), "Not enough planks: 3 more needed");
await check((v, card) => only(v, card, { blocked: null, no_room: true, gives: [{ id: "planks", name: "planks" }] as Card["gives"] }), "Full: planks");
await check((v, card) => told(v, card, block([], "Held for now.")), "Held for now.");
await check((v, card) => told(v, card, { ...block([]), waits_for: ["unfelt"], unfelt: "hungry" }), "not hungry");

// a finished job's row keeps its own look and words; its part of both bars is dimmed too
const done = await open((v, card) => ({ ...v, mixes: v.mixes.map((m) => ({ ...m, parts: m.parts.map((x) => (x.kind === "card" && x.card === card ? { ...x, finished: true } : x)) })) }));
faded(done.p);
assert.equal(done.head, 1);
assert.ok(all(done.p, ".tq-bar > .faded").length > 0, "and in the list of mixes");
