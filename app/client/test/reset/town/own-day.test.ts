// A crew of one named person is that person's row (SC72): the face, the line, the bar and what the work brings, and the arrow with the
// mix's name and split to their day, which is named after them. The row is there once.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

const hard = payload<Wire["Shown"]>("place/hard").view;
const set = new Set(hard.days.map((d) => d.owner));
const them = hard.people.find((x) => x.at_place?.id === "town" && !set.has(x.person))!;
const job = hard.cards.find((c) => c.gives.some((s) => hard.stores.some((x) => x.store === s.id)))!;
const theirs = hard.days.slice(1).find((d) => d.kind === "person")!;
const mix = hard.mixes.find((m) => m.mix === (theirs.running ?? theirs.active))!;
const day: Wire["Day"] = { ...theirs, owner: "one", name: them.name, kind: "crew", person: them.person };

const town = async (card: string | null, parts: Wire["View"]["mixes"][number]["parts"] = mix.parts): Promise<Page> => {
  const change = (v: Wire["View"]): Wire["View"] => ({
    ...v, days: [...v.days, day],
    mixes: v.mixes.map((m) => (m.mix === mix.mix ? { ...m, parts } : m)),
    people: v.people.map((x) => (x.person === them.person ? { ...x, card, doing: `${them.name}: ${card ? job.name : "at work"}` } : x)),
    cards: v.cards.map((c) => (c.card === job.card ? { ...c, ready_at: v.at + 60, work: 120, progress: { since: v.at, done_ms: 60_000, gain_ms: 1000, whole_ms: 120_000 } } : c)),
  });
  const p = await page(["place/hard"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), change); });
  p.root.querySelector('.tab[data-tab="town"]')!.click();
  await wait(5);
  return p;
};
const rows = (p: Page): FakeEl[] => p.root.querySelectorAll(".townsfolk .to-person").filter((b) => b.dataset["owner"] === "one");

let p = await town(job.card);
assert.equal(rows(p).length, 1, "the day is on one row");
const [row] = rows(p) as [FakeEl];
assert.ok(row.parent!.className.includes("place-person"), "it is the person's row, not a crew's name");
assert.ok(row.querySelector(".face"));
assert.equal(row.querySelector(".person-name")!.textContent, `${them.name}: ${job.name}`);
assert.ok(row.querySelector(".person-work .card-fill"), "the job's bar");
assert.ok(row.querySelector(".person-gives")!.textContent.includes(hard.stores.find((s) => job.gives.some((g) => g.id === s.store))!.name), "what it brings");
assert.ok(row.querySelector(".person-mix")!.textContent.includes(mix.name));
assert.equal(row.querySelectorAll(".mix-split > span").length, mix.parts.length);
assert.ok(!row.querySelector(".heard-only")!.textContent.includes("crew"), "the day is named after the person");

// a mix that is the job they are on alone says nothing the row does not (by its parts, whatever it is called): the arrow stays
for (const [parts, shown] of [
  [[{ kind: "card", card: job.card, share: 100, name: job.name, finished: false }], false],
  [[{ kind: "card", card: "other", share: 100, name: job.name, finished: false }], true],
  [[{ kind: "card", card: job.card, share: 60, name: job.name, finished: false }, { kind: "card", card: "other", share: 40, name: "x", finished: false }], true],
] as const) {
  p = await town(job.card, [...parts]);
  const [on] = rows(p) as [FakeEl];
  assert.equal(on.querySelector(".person-mix") !== null, shown, JSON.stringify(parts.map((x) => [x.card, x.share])));
  assert.equal(on.querySelector(".mix-split") !== null, shown);
}

// on nothing that may be named: the line, and no bar or anything about what it brings
p = await town(null);
const [bare] = rows(p) as [FakeEl];
assert.equal(bare.querySelector(".person-name")!.textContent, `${them.name}: at work`);
assert.equal(bare.querySelector(".person-work")!.hidden, true);
assert.equal(bare.querySelector(".card-give"), null);

// while a crew of several has them (811), "with {crew}" stands where the mix would, and the press opens that crew's day
const crew = hard.days.find((d) => d.kind === "crew")!;
day.crew_has = crew.owner;
p = await town(job.card);
const had = p.root.querySelectorAll(".townsfolk .to-person").filter((b) => b.parent!.querySelector(".person-name")?.textContent.startsWith(them.name));
assert.equal(had.length, 1);
assert.equal(had[0]!.querySelector(".person-mix")!.textContent, `with ${crew.name}`);
assert.equal(had[0]!.querySelector(".mix-split"), null);
assert.equal(had[0]!.dataset["owner"], crew.owner);

// with no crew to name, a mix that gets none of the day isn't said either (814)
day.crew_has = null;
day.mix_has = 0;
p = await town(job.card);
const none = [...p.root.querySelectorAll(".townsfolk .to-person")].filter((b) => b.parent!.querySelector(".person-name")?.textContent.startsWith(them.name));
assert.equal(none[0]!.querySelector(".person-mix"), null);
