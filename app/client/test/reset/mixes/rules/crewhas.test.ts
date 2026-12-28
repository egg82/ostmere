// While a crew of several has somebody and their own mix gets no hours (811), their page shows the crew's lines and the claims as lines
// of the day, "with {crew}" stands where their mix would be said to be on, and nothing says that it is.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, choose, page, wait } from "../../page";
import { rulesPage, atRest, rows, type View } from "../rules";
import { all, one, press } from "../editor/helpers";

/** Ann's day on the player's first mix, with the second card as her crew's line and a claim beside it, and the crew's own row. */
const hers = (v: View, over: Partial<Wire["Day"]> = {}, rowed = true): View => {
  const mix = v.days[0]!.running ?? v.mixes[0]!.mix;
  const day = { ...v.days[0]!, owner: "ann", name: "Ann", kind: "person" as const, active: mix, running: mix, job: null, rules: [], holding: [], passed: [], and_waits: [], rule_on: null, crew_has: "crew", mix_has: 0,
    job_parts: [{ card: v.cards[1]!.card, share: 6200 }], claims: [{ source: "rounds", name: "Rounds", share: 1800, fails: false, ends: false }], ...over };
  const crew = { ...v.days[0]!, owner: "crew", name: "Stone crew", kind: "crew" as const, active: null, running: null, rules: [] };
  return { ...v, days: [v.days[0]!, day, ...(rowed ? [crew] : [])] };
};
const open = async (over: Partial<Wire["Day"]> = {}, rowed = true) => {
  const p = await page(["mixes/small"], (server) => {
    const sent = server.open.bind(server);
    server.open = async () => changed(await sent(), (v) => hers(v, over, rowed));
  });
  press(all(p, ".th-edit")[0]!);
  await wait(200);
  choose(p, ".mix-head .head-pick", "ann");
  await wait(200);
  return p;
};
const saidOn = (p: Awaited<ReturnType<typeof open>>): boolean => all(p, ".mt-on, .mt-mixlist .tq-note").some((n) => n.textContent.includes("on now"));

let p = await open();
const name = p.held.view!.cards[1]!.name;
const lines = all(p, ".mix-rows .mt-part").map((n) => n.textContent);
assert.equal(lines.length, 2, lines.join("|"));
assert.ok(lines[0]!.includes(name) && lines[0]!.includes("62%") && lines[1]!.includes("Rounds") && lines[1]!.includes("18%"), lines.join("|"));
assert.ok(one(p, ".mix-rows .idle").textContent.includes("20%"));
assert.equal(one(p, ".mt-crew").textContent, "with Stone crew");
assert.equal(one(p, ".mt-on").textContent, "");
assert.equal(one(p, ".mt-has").textContent, "0%");
assert.ok(!saidOn(p));
assert.equal(all(p, ".mt-mixlist .tq-row.on").length, 0);
assert.ok(all(p, ".mix-rows .mt").length > all(p, ".mix-rows .plain").length, "their mix is still there to change");
press(one(p, ".mt-crew"));
await wait(200);
assert.equal(one(p, ".mt-crew").hidden, true);
assert.equal(all(p, ".mix-rows .mt-part").length, 0);

// a crew with no row has no "with": its lines stand alone, and the mix is still not on
p = await open({}, false);
assert.equal(one(p, ".mt-crew").hidden, true);
assert.equal(all(p, ".mix-rows .mt-part").length, 2);
assert.ok(!saidOn(p));

// a job that leaves the mix nothing goes first: "after {job}", with the claim still a line and nothing idle
const job = p.held.view!.cards[1]!.card;
p = await open({ job, job_parts: [], claims: [{ source: "rounds", name: null, share: 1800, fails: false, ends: false }] });
assert.equal(one(p, ".mt-on").textContent, `after ${name}`);
assert.equal(one(p, ".mt-crew").textContent, "with Stone crew");
assert.equal(all(p, ".mix-rows .idle").length, 0);
assert.ok(one(p, ".mix-rows .mt-part").textContent.includes("18%"));

// the rules page: the rule of theirs that holds is not "on", nor is what is for otherwise
const rule = { kind: "mix" as const, and_when: null, when: { kind: "otherwise" as const }, mix: "m1" };
const r = await rulesPage((v) => hers(v, { rules: [rule], holding: [0], rule_on: 0 }));
choose(r, ".rules-page .head-pick", "ann");
assert.ok(!rows(r).map((row) => atRest(row)[4]!).some((why) => why.includes("on now")), rows(r).map((row) => atRest(row).join(" ")).join("|"));

// what is beside the mix's name is the server's (814): at a part the mix is on and its rows are still shares of the mix
const has = (q: Awaited<ReturnType<typeof open>>): string | null => (one(q, ".mt-has").hidden ? null : one(q, ".mt-has").textContent);
p = await open({ crew_has: null, mix_has: 4000, job_parts: [{ card: job, share: 4200 }] });
assert.equal(has(p), "40%");
assert.equal(one(p, ".mt-on").textContent, "on now");
assert.equal(all(p, ".mt-mixlist .tq-row.on").length, 1);
assert.ok(one(p, ".mix-rows .idle").textContent.includes("20%"), "the idle row is the mix's own, not what the lines leave");

p = await open({ crew_has: null, mix_has: null, job_parts: [], claims: [] });
assert.equal(has(p), null);

// two jobs that only together leave it nothing: two lines, no "after", and it isn't on
p = await open({ crew_has: null, job_parts: [{ card: job, share: 5000 }, { card: p.held.view!.cards[0]!.card, share: 5000 }], claims: [] });
assert.equal(has(p), "0%");
assert.equal(all(p, ".mix-rows .mt-part").length, 2);
assert.equal(one(p, ".mt-on").textContent, "");
assert.ok(!saidOn(p));
assert.equal(all(p, ".mt-mixlist .tq-row.on").length, 0);
const none = await rulesPage((v) => hers(v, { crew_has: null, rules: [rule], holding: [0], rule_on: 0 }));
choose(none, ".rules-page .head-pick", "ann");
assert.ok(!rows(none).map((row) => atRest(row)[4]!).some((why) => why.includes("on now")));
