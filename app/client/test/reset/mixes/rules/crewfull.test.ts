// The line of a crew's day is read as a row of any mix (831): where the store is full it says so, and what is wasted (SC43). A store's
// own total counts each person's work once: a crew of several says again what its people's days hold.
// A line of one person's day says the same, with their own part of the waste (838).
import assert from "node:assert/strict";
import { rateOf, writeRate } from "../../../../src/reset/head/rates";
import { wasteAt } from "../../../../src/reset/head/storeorder";
import { fullOf } from "../../../../src/reset/work/facts";
import { changed, choose, page, payload, wait } from "../../page";
import type { View } from "../rules";
import { all, open as openRow, press } from "../editor/helpers";

const small = payload<{ kind: "view"; view: View }>("mixes/small").view;
const waste = small.days[0]!.full[0]!;   // c04, into s04
const full = (s: View["stores"][number]): View["stores"][number] => (s.store === waste.store ? { ...s, cap: s.now!.value, now: { ...s.now!, rate: 0, limit: s.now!.value } } : s);

// `seeded`: a line that a mix can hold, so a day with no mix shows it as the row of a new one
const open = async (mixed: boolean, seeded = false, crewed = true, room = false) => {
  const p = await page(["mixes/small"], (server) => {
    const sent = server.open.bind(server);
    server.open = async () => changed(await sent(), (v): View => {
      const mix = mixed ? v.mixes[0]!.mix : null;
      const crew = { ...v.days[0]!, owner: "crew", name: crewed ? "Stone crew" : "Ann", kind: crewed ? "crew" as const : "person" as const, active: mix, running: mix, job: null, rules: [], holding: [], passed: [], and_waits: [], rule_on: null,
        job_parts: mixed ? [] : [{ card: waste.card, share: 6000 }], line_waits: [], full: room ? [] : [{ ...waste, wasted: 500 }] };
      const cards = v.cards.map((c) => (seeded && c.card === waste.card ? { ...c, mixable: true, stages: [], crews_job: false, theirs: null } : c));
      return { ...v, cards, stores: room ? v.stores : v.stores.map(full), days: [v.days[0]!, crew] };
    });
  });
  press(all(p, ".th-edit")[0]!);
  await wait(20);
  choose(p, ".mix-head .head-pick", "crew");
  await wait(20);
  return p;
};
const text = (p: Awaited<ReturnType<typeof open>>, rows: string): string => all(p, rows).map((n) => n.textContent).join("|");

let p = await open(false);
const line = text(p, ".mix-rows .mt-part");
assert.ok(line.includes(`${waste.name} full`), line);
assert.ok(line.includes(`0.5 an hour wasted`), line);

p = await open(false, true);
const own = text(p, ".mix-rows .mt[data-part].open");
assert.ok(own.includes(`0.5 an hour wasted`), own);

p = await open(true);
openRow(p, 2);
await wait(20);
const row = text(p, ".mix-rows .mt[data-part].open");
assert.ok(row.includes(`0.5 an hour wasted`), row);

p = await open(false, false, false);
const theirs = text(p, ".mix-rows .mt-part");
assert.ok(theirs.includes(`${waste.name} full`), theirs);
assert.ok(theirs.includes(`0.5 an hour wasted`), theirs);

p = await open(false, false, false, true);
const store = small.stores.find((s) => s.store === waste.store)!;
const roomy = text(p, ".mix-rows .mt-part");
assert.ok(roomy.includes(waste.name) && roomy.includes(`${writeRate(rateOf(store))} an hour`), roomy);
assert.ok(!roomy.includes("wasted"), roomy);

// a crew of several says again what its people's days say; a crew of one person is that person's day, and says it once
const days = (person: string | null): View => ({ ...small, stores: small.stores.map(full), days: [small.days[0]!, { ...small.days[0]!, owner: "crew", kind: "crew" as const, person }] });
const total = (view: View): number[] => [fullOf(view, waste.card)[0]!.wasted, wasteAt(view, view.stores.find((s) => s.store === waste.store)!, view.at).reduce((sum, w) => sum + w.wasted, 0)];
assert.deepEqual(total(days(null)), [waste.wasted, waste.wasted]);
assert.deepEqual(total(days("ann")), [2 * waste.wasted, 2 * waste.wasted]);
