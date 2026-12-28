// A crew's job or a mix that gets nothing, and the day of somebody with no mix who has lines from the sheets (818).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { changed, choose, page, wait } from "../page";
import { all, one, press } from "../mixes/editor/helpers";

/** Ann has two of the cards as lines of her day and no mix, and the crew has its own row. */
const hers = (over: Partial<Wire["Day"]>) => (v: NonNullable<Awaited<ReturnType<typeof page>>["held"]["view"]>) => {
  const day = { ...v.days[0]!, owner: "ann", name: "Ann", kind: "person", person: null, active: null, running: null, job: null, job_has: null, rules: [], holding: [], passed: [], and_waits: [], rule_on: null, crew_has: "crew", mix_has: null, claims: [],
    may_add: v.cards.map((c) => c.card), job_parts: [{ card: v.cards[0]!.card, share: 6000 }, { card: v.cards[1]!.card, share: 3000 }], ...over };
  const crew = { ...v.days[0]!, owner: "crew", name: "Stone crew", kind: "crew", active: null, running: null, rules: [], job_parts: [], claims: [] };
  return { ...v, cards: v.cards.map((c) => ({ ...c, mixable: true, stages: [], most: 0, crews_job: !day.may_add.includes(c.card), theirs: null })), days: [v.days[0]!, day, crew] };
};
const open = async (over: Partial<Wire["Day"]> = {}) => {
  const p = await page(["mixes/small"], (server) => {
    const sent = server.open.bind(server);
    server.open = async () => changed(await sent(), hers(over) as never);
  });
  press(all(p, ".th-edit")[0]!);
  await wait(200);
  choose(p, ".mix-head .head-pick", "ann");
  await wait(200);
  return p;
};
type Page = Awaited<ReturnType<typeof open>>;
const idle = (p: Page): string => one(p, ".mix-rows .idle").textContent;
const save = (p: Page): boolean => all(p, ".mix-foot button").some((b) => !b.hidden && b.textContent === "Save");

// the day's lines are the new mix's rows, once each, and nothing to save until one changes
let p = await open();
assert.equal(all(p, ".mix-rows [data-part]").length, 2);
assert.equal(all(p, ".mix-rows .mt-part").length, 0);
assert.ok(idle(p).includes("10%"), idle(p));
assert.ok(!save(p));

// "with" opens the crew's day, and Back comes back to hers, and only then leaves the editor
press(one(p, ".mt-crew"));
await wait(200);
assert.equal(all(p, ".mix-rows [data-part]").length, 0);
history.back();
await wait(200);
assert.equal(all(p, ".mix-page").length, 1);
assert.equal(all(p, ".mix-rows [data-part]").length, 2);
history.back();
await wait(200);
assert.equal(all(p, ".mix-page").length, 0);

// a line that is the crew's is none of a mix of hers: it stays a line of the day, once
p = await open({ may_add: [p.held.view!.cards[0]!.card] });
assert.equal(all(p, ".mix-rows [data-part]").length, 1);
assert.equal(all(p, ".mix-rows .mt-part").length, 1);
assert.ok(idle(p).includes("10%"), idle(p));

// a job that has the day: "after", no number beside the name, no "with", and the job has its percent beside claims
p = await open();
const job = p.held.view!.cards[2]!.card;
p = await open({ active: p.held.view!.mixes[0]!.mix, running: p.held.view!.mixes[0]!.mix, job, job_has: 8200, job_parts: [], mix_has: 0, claims: [{ source: "rounds", name: "Rounds", share: 1800, fails: false, ends: false }] });
assert.equal(one(p, ".mt-has").hidden, true);
assert.equal(one(p, ".mt-job .mt-r").textContent, "82%");

// Layout, which fake-dom cannot draw (src/reset/css/mixes.css): the number beside the mix's name stands level with the name
const css = readFileSync("src/reset/css/mixes.css", "utf8");
const rule = (selector: string): string => css.split("\n").filter((line) => line.startsWith(`${selector} {`)).join("\n");
assert.ok(rule(".mt-has").includes("align-self: center;"));
// and the job's percent ends the job's first line, as a line's share does, not a line of its own under the bar
assert.ok(rule(".mt-job .card-track").includes("order: 1;"));
assert.ok(rule(".mt-job .mt-job-name").includes("margin-right: auto;"));
assert.ok(rule(".mt-job .mt-r").includes("margin-left: .75rem;"));
