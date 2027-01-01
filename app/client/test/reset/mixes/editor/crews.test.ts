// Another crew's job is nowhere on offer for a row that can't take it: not as a mix that holds one, straight or through another, not
// inside a mix there, and a draft the browser kept loses it unless the saved mix has it.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { Drafts } from "../../../../src/reset/mixes/drafts";
import { Editing } from "../../../../src/reset/mixes/editing";
import { offered } from "../../../../src/reset/mixes/editor/offered";
import { listed, mayRun, offers } from "../../../../src/reset/mixes/shares";
import { payload } from "../../page";

const base = payload<Wire["Shown"]>("first_day").view;
const card = (id: string, crews_job: boolean): Wire["Card"] => ({ ...base.cards[0]!, card: id, crews_job, mixable: true, most: 0 });
const job = (id: string, share: number) => ({ kind: "card" as const, card: id, share, name: id, finished: false });
const inner = (mix: string, share: number) => ({ kind: "mix" as const, mix, share });
const mix = (id: string, ...parts: Wire["Mix"]["parts"]): Wire["Mix"] => ({ mix: id, name: id, parts, retired: null });
const player = { ...base.days[0]!, active: null, running: null, rules: [], may_add: ["ours"], kept_out: ["theirs"] };
const hers = { ...player, owner: "n1", kind: "crew" as const, may_add: ["theirs"], kept_out: ["ours"], active: "hers", running: "hers" };
const view = {
  ...base,
  cards: [card("any", false), card("ours", true), card("theirs", true)],
  mixes: [mix("hers", job("theirs", 10_000)), mix("round", inner("hers", 10_000)), mix("mine", job("any", 5000), job("ours", 5000))],
  days: [player, hers],
};

assert.deepEqual(view.mixes.map((m) => mayRun(view, player, m.mix)), [false, false, true]);
assert.deepEqual(view.mixes.map((m) => mayRun(view, hers, m.mix)), [true, true, false]);

// while her job has no card the list still has such a mix, which names the job, and nothing else offers it
const shut = { ...view, cards: view.cards.filter((c) => c.card !== "theirs") };
assert.deepEqual([view, shut].map((v) => v.mixes.map((m) => listed(v, player, m))), [[false, false, true], [true, true, true]]);
assert.deepEqual(shut.mixes.map((m) => offers(shut, player, m)), [false, false, true]);

// inside another mix: only those the row can take
const empty = mix("empty");
assert.deepEqual(offered(view, empty, [], player).filter((r) => r.kind === "mix").map((r) => r.id), ["mine"]);

// a crew of one named person is that person's day (790): it takes every job that is nobody else's, and a crew of more only its own
const jobs = (day: Wire["Day"]): string[] => offered(view, empty, [], day).filter((r) => r.kind === "card").map((r) => r.id);
assert.deepEqual(jobs({ ...hers, person: "p1" }), ["any", "theirs"]);
assert.deepEqual(jobs(hers), ["theirs"]);

// a mix with nothing in it is on no list to choose from (790)
const none = { ...view, mixes: [...view.mixes, mix("bare"), mix("still", job("any", 0))] };
assert.deepEqual(offered(none, empty, [], player).filter((r) => r.kind === "mix").map((r) => r.id), ["mine"]);

// a row with no mix of its own opens on none, not on hers nor on one that it could take
assert.equal(new Editing(view, new Drafts(null)).mix.mix, "");

// with none chosen for it, a day that a rule has on opens on that mix, not on the first it could take
const ruled = new Editing({ ...view, days: [player, { ...hers, active: null, running: "round" }] }, new Drafts(null));
ruled.owner = "n1";
assert.equal(ruled.mix.mix, "round");

// a draft kept from before: the player's loses her job and her mix, hers keeps them
const stale = [job("any", 4000), job("theirs", 4000), inner("hers", 2000)];
const fitted = (key: string, owner?: string) => {
  const drafts = new Drafts(null);
  drafts.keep(key, { from: [], steps: [], now: stale, owner });
  drafts.fit(view);
  return drafts.of(key, []).now;
};
assert.deepEqual(fitted("", undefined), [job("any", 10_000)], "a draft that names no row is the player's");
assert.deepEqual(fitted("", "n1"), stale);
assert.deepEqual(fitted("mine"), [job("any", 10_000)], "a mix that no crew's day names is the player's");
assert.deepEqual(fitted("round"), [job("any", 6667), inner("hers", 3333)], "what the saved mix has stays");
assert.deepEqual(fitted("hers"), stale, "a mix that her day names is hers");

// a day with no mix shows none, never the player's first one: what is built there is saved as a new mix and put on for that day
const main = mix("main", job("any", 10_000));
const bare = { ...hers, active: null, running: null, may_add: [] };
const theirDay = new Editing({ ...view, mixes: [main], days: [{ ...player, active: "main", running: "main" }, bare] }, new Drafts(null));
theirDay.owner = "n1";
assert.equal(theirDay.mix.mix, "");
const before = JSON.stringify(main);
theirDay.drafts.keep("", { from: [], steps: [[]], now: [job("any", 10_000)], owner: "n1" });
assert.deepEqual(theirDay.saving().map((a) => [a.kind, "mix" in a && a.mix, "owner" in a && a.owner]), [["save_mix", "mix_2", false], ["run_mix", "mix_2", "n1"]]);
assert.equal(JSON.stringify(main), before);
// a new mix begun on one day is not another's
theirDay.drafts.keep("", { from: [], steps: [[]], now: [job("any", 10_000)], owner: player.owner });
assert.deepEqual(theirDay.draft.now, []);
