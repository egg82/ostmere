// A tap on a staged job starts it, with no card in the way; the share's keys stay in its opened card (869).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, payload } from "../../page";
import { at, row, sheet, tap } from "../tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const JOB = { share_ask: true, one_tap: "start", group: "could_start", tap_takes: 2400 } as const;
const PART: Wire["Part"] = { kind: "card", card: "x0", share: 2000, name: null, finished: false };
const view = at([JOB, { ...JOB, nobody_on: true }, { ...JOB, one_tap: null }], {
  opened: null, queued: [], days: [{ ...base.days[0]!, owner: "player", running: "main", active: "main", job: null }],
  mixes: [{ ...base.mixes[0]!, mix: "main", name: "Main", parts: [PART], retired: null }],
});
const sent: Wire["Action"][] = [];
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.act = async (request) => { sent.push(request.action); return { kind: "view", view } as Wire["Shown"]; };
});

assert.equal(row(p, "x0").querySelector(".card-foot")!.textContent, "40 minutes");
await tap(p, "x0");
await tap(p, "x1");
assert.deepEqual(sent, ["x0", "x1"].map((card) => ({ kind: "send", card, person_ids: [] })));
await tap(p, "x2");
assert.equal(sent.length, 2, "one that no tap has the hands for opens with its question");
assert.equal(sheet(p, "x2").querySelector(".card-ask")!.hidden, false);
