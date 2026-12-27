// The card that the hands are on keeps "Add to Next" like every other: a press puts one more of it there (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait } from "../page";

type Shown = Wire["Shown"];
const day = payload<Shown>("first_day").view, card = day.cards[3]!;
const run = (done_work: number): Wire["View"]["queued"][number] => ({ kind: "run", times: 1, before_rules: false, after_job: null, card: card.card, name: card.name, left_s: null, work: 5, done_work, held: null, kept_stores: [], lacks: [] });
const p = await page(["first_day"]);
const inNext = async (queued: Wire["View"]["queued"], queued_on: number | null): Promise<boolean> => {
  const cards = day.cards.map((c) => (c === card ? { ...c, queue_as: "run" as const } : c));
  p.held.take(changed({ kind: "view", view: day } as Shown, (v) => ({ ...v, cards, queued, queued_on })));
  await wait();
  const row = p.root.querySelectorAll(".work-card").find((n) => n.querySelector(".card-title")?.textContent === card.name)!;
  return !row.querySelector(".card-queue")!.hidden;
};
assert.equal(await inNext([run(0)], null), true);
assert.equal(await inNext([run(2)], 0), true);
assert.equal(await inNext([run(2), run(0)], 0), true);
