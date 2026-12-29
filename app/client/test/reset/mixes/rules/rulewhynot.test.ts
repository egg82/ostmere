// A rule that waits on a need or a season which isn't there says so with "not" and its name, alone or as the second of two (SC75).
import assert from "node:assert/strict";
import { atRest, onStore, rows, rulesPage, share, units, withCaps, withRules, type Rule, type View } from "../rules";

const COLD: Rule["when"] = { kind: "need", need: "n02", name: "cold" };
const DRY: Rule["when"] = { kind: "season", season_id: "dry", name: "The dry" };
const LOW = onStore("s00", false, units(3), share(100), "buttons");
const mix = (when: Rule["when"], and_when: Rule["when"] | null = null): Rule => ({ kind: "mix", when, and_when, mix: "m1" }) as Rule;

const p = await rulesPage((v: View) => withCaps({ s00: 10 })(withRules([mix(COLD), mix(DRY), mix(LOW, COLD), mix(COLD, LOW)],
  { holding: [], and_waits: [2] })(v)));
assert.deepEqual(rows(p).map((r) => atRest(r)[4]!).slice(0, 2), ["not cold", "not the dry"]);
// of two, the first that doesn't hold
assert.deepEqual(rows(p).map((r) => atRest(r)[4]!).slice(2, 4), ["not cold", "not cold"]);
