// The seasons in a rule's "When" (SC75): the one the head's card shows, the one it names next, and any a rule already names, between
// the needs and the stores, once each. A season rule runs mixes alone.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { waitGroups } from "../../../src/reset/mixes/rules/rulechoices";
import type { ScreenContext } from "../../../src/reset/shell/screen";
import type { FakeEl } from "../../fake-dom";
import type { Page } from "../page";
import { offered, onScreen, onStore, open, pick, picked, press, rows, rulesPage, sent, share, units, withRules, type Rule, type View } from "./rules";

const NEEDS: View["rule_needs"] = [{ need: "n1", name: "Need one", met_by: [{ id: "c01", name: "Job one" }] }];
const card = (next: [string, string] | null): View["season"] =>
  ({ season_id: "dry", name: "Season one", effects: [], next_id: next?.[0] ?? null, next: next?.[1] ?? null, days_left: next ? 3 : null });
const inSeason = (id: string, name: string): Rule => ({ kind: "mix", when: { kind: "season", season_id: id, name }, mix: "m1" });
const OTHER: Rule = { kind: "mix", when: { kind: "otherwise" }, mix: "m1" };
const at = (season: View["season"], rules: Rule[] = [OTHER], needs = NEEDS) => (v: View): View => ({ ...withRules(rules)(v), season, rule_needs: needs });

const make = (p: Page): FakeEl => {
  press(p.root.querySelector(".rule-make")!);
  return rows(p).find((r) => r.classList.contains("open"))!;
};
const seasons = (row: FakeEl): string[] => offered(row, "when").filter((v) => v.startsWith("season "));
const headings = (row: FakeEl): string[] => row.querySelector(".rule-when")!.parentNode!.querySelectorAll(".group-title").map((h) => h.textContent);
const tiles = (row: FakeEl): string[] => row.querySelector(".rule-when")!.parentNode!.querySelectorAll(".mix-tile")
  .filter((t) => t.getAttribute("data-value")!.startsWith("season ")).map((t) => t.textContent);

// before the head shows the season's card there is no group
let row = make(await rulesPage(at(null)));
assert.deepEqual(seasons(row), []);
assert.ok(!headings(row).includes("Seasons"), "no heading over nothing");

// with the card: the one it is, between Needs and Stores, and nothing of another
row = make(await rulesPage(at(card(null))));
assert.deepEqual(seasons(row), ["season dry"]);
assert.deepEqual(tiles(row), ["Season one"]);
assert.equal(headings(row)[1], "Seasons");
assert.equal(headings(row).length, 3);
assert.equal(picked(row, "when"), "need n1", "a new rule starts on a need");

// the next one, once the card names it
row = make(await rulesPage(at(card(["wet", "Season two"]))));
assert.deepEqual(seasons(row), ["season dry", "season wet"]);
assert.deepEqual(tiles(row), ["Season one", "Season two"]);

// with no needs a new rule starts on a store, not on a season
const bare = await rulesPage(at(card(null), [OTHER], []));
assert.equal(picked(make(bare), "when"), `store ${bare.held.view!.stores[0]!.store}`);

// one that only a rule names, with a card or with none
row = make(await rulesPage(at(null, [inSeason("cold", "Season three"), OTHER])));
assert.deepEqual(seasons(row), ["season cold"]);
assert.deepEqual(tiles(row), ["Season three"]);

// somebody else's day is the player's to set, so its rule names it too
row = make(await rulesPage((v) => {
  const mine = at(card(null))(v);
  return { ...mine, days: [...mine.days, { ...mine.days[0]!, owner: "crew", rules: [inSeason("cold", "Season three")] }] };
}));
assert.deepEqual(seasons(row), ["season dry", "season cold"]);

// each once, however many say it
row = make(await rulesPage(at(card(["wet", "Season two"]), [inSeason("dry", "Season one"), inSeason("wet", "Season two"), inSeason("wet", "Season two"), OTHER])));
assert.deepEqual(seasons(row), ["season dry", "season wet"]);
// the list itself has each once: the sheet's tiles are by id, and would hide a second
const twice = at(card(["wet", "Season two"]), [inSeason("dry", "Season one"), inSeason("wet", "Season two"), OTHER])(bare.held.view!);
assert.deepEqual(waitGroups({ word: (id: string) => id } as unknown as ScreenContext, twice).find((g) => g.id === "seasons")!.choices.map((c) => c.id), ["season dry", "season wet"]);

// a season picked on a new rule that had a job: the job goes, and Use offers no jobs
const jobs = (r: FakeEl): string[] => offered(r, "use").filter((v) => v.startsWith("tap "));
const p = await rulesPage(at(card(null)));
const mix = p.held.view!.mixes[0]!.mix;
row = make(p);
assert.equal(picked(row, "use"), "tap c01");
pick(row, "when", "season dry");
assert.equal(picked(row, "when"), "season dry");
assert.equal(picked(row, "use"), `mix ${mix}`);
assert.deepEqual(jobs(row), []);
assert.ok(onScreen(row.querySelector(".rule-add")!));
assert.deepEqual((await sent(p, () => { press(row.querySelector(".rule-add")!); }) as { rules: unknown[] }[])[0]!.rules[0],
  { kind: "mix", when: { kind: "season", season_id: "dry", name: null }, mix });

// and on a rule that is there
const tapped: Rule = { kind: "tap", when: { kind: "need", need: "n1", name: "Need one" }, card: "c01", name: "Job one" };
const q = await rulesPage(at(card(null), [tapped, onStoreRule(), OTHER]));
row = rows(q)[0]!;
open(row);
const after = await sent(q, () => { pick(row, "when", "season dry"); }) as { rules: unknown[] }[];
assert.deepEqual(after[0]!.rules[0], { kind: "mix", when: { kind: "season", season_id: "dry", name: null }, mix });

function onStoreRule(): Rule {
  return { kind: "mix", when: onStore("s1", false, units(1), share(100)), mix: "m1" };
}
