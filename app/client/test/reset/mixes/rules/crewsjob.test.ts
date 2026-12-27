// While a crew's job has somebody (781), their page shows that job with its time and its bar, and their mix says that it comes after,
// never that it is on. Next is the player's alone.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, choose, page, wait } from "../../page";
import { onStore, rows, rulesPage, share, units, atRest, withCaps, type View } from "../rules";
import { all, one, press } from "../editor/helpers";

/** A second day, Ann's, on the player's first mix, with the second card as the job that has her. */
const hers = (v: View, over: Partial<Wire["Day"]> = {}): View => {
  const job = { ...v.cards[1]!, ready_at: v.at + 3600, progress: { since: v.at, done_ms: 3_600_000, gain_ms: 1000, whole_ms: 7_200_000 }, work: 7200, stages: [{ stage: 1, done: false, takes: [], waits: [] }] };
  const mix = v.days[0]!.running ?? v.mixes[0]!.mix;
  const day = { ...v.days[0]!, owner: "ann", name: "Ann", kind: "person" as const, job: job.card, active: mix, running: mix, rules: [], holding: [], passed: [], and_waits: [], rule_on: null, ...over };
  return { ...v, cards: v.cards.map((c) => (c.card === job.card ? job : c)), days: [{ ...v.days[0]!, job: null }, day] };
};
const run = { kind: "run" as const, times: 1, before_rules: false, after_job: null, held: null, card: "cut", name: "Cut", left_s: null, work: 40, done_work: 10, kept_stores: [], lacks: [], laid: [] };

// the rules page: the first rule of theirs that holds runs once the job is done, whatever the player's Next holds
const rule = { kind: "mix" as const, and_when: null, when: onStore("s00", false, units(3), share(100), "buttons"), mix: "m2" };
let p = await rulesPage((v) => withCaps({ s00: 10 })({ ...hers(v, { rules: [rule, { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }], holding: [0] }), queued_on: 0, queued: [run], queued_can: true }));
choose(p, ".rules-page .head-pick", "ann");
const job = p.held.view!.cards[1]!.name;
assert.deepEqual(rows(p).map((r) => atRest(r)[4]!), [`after ${job}`, ""]);

// their day in the editor
p = await page(["mixes/small"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => hers(v));
});
press(all(p, ".th-edit")[0]!);
await wait(200);
assert.equal(one(p, ".mt-job").hidden, true);
choose(p, ".mix-head .head-pick", "ann");
await wait(200);
const card = p.held.view!.cards[1]!;
assert.equal(one(p, ".mt-job").hidden, false);
assert.equal(one(p, ".mt-job-name").textContent, card.name);
assert.ok(one(p, ".mt-job-when").textContent.length > 0);
assert.ok(one(p, ".mt-job .card-fill"));
assert.equal(one(p, ".mt-on").textContent, `after ${card.name}`);
const notes = all(p, ".mt-mixlist .tq-note").map((n) => n.textContent);
assert.ok(notes.some((n) => n.startsWith(`after ${card.name}`)) && !notes.some((n) => n.includes("on now")), notes.join("|"));
assert.equal(all(p, ".mt-mixlist .tq-row.on").length, 0);

// with a part of their day it is a line under the mix's rows, with its share, its time and its bar, and nothing says "after" (807)
p = await page(["mixes/small"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => hers(v, { job: null, job_parts: [{ card: v.cards[1]!.card, share: 3333 }] }));
});
press(all(p, ".th-edit")[0]!);
await wait(200);
assert.equal(all(p, ".mt-part").length, 0);
choose(p, ".mix-head .head-pick", "ann");
await wait(200);
assert.equal(one(p, ".mt-job").hidden, true);
const part = one(p, ".mix-rows .mt-part");
assert.ok(part.textContent.includes(card.name) && part.textContent.includes("33%"), part.textContent);
assert.ok(one(p, ".mt-part .mt-job-when").textContent.length > 0);
assert.ok(one(p, ".mt-part .card-fill"));
assert.ok(!all(p, ".mt-on, .mt-mixlist .tq-note").some((n) => n.textContent.includes("after ")));

// with no mix of theirs on, the job's line stands and nothing says that all of the day is idle
p = await page(["mixes/small"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => hers(v, { job: null, active: null, running: null, job_parts: [{ card: v.cards[1]!.card, share: 8200 }] }));
});
press(all(p, ".th-edit")[0]!);
await wait(200);
choose(p, ".mix-head .head-pick", "ann");
await wait(200);
assert.equal(all(p, ".mix-rows .mt-part").length, 1);
assert.equal(all(p, ".mix-rows .idle").length, 0);

// nor while a job has all of it
p = await page(["mixes/small"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => hers(v, { active: null, running: null }));
});
press(all(p, ".th-edit")[0]!);
await wait(200);
choose(p, ".mix-head .head-pick", "ann");
await wait(200);
assert.equal(all(p, ".mix-rows .idle").length, 0);
