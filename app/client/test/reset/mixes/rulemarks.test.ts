// The two marks of a rule on a store (SC75): each a number or a percent by itself, set by taps alone, never across each other.
// The first store holds 10.
import assert from "node:assert/strict";
import type { FakeEl } from "../../fake-dom";
import { changed, wait, type Page } from "../page";
import { all, atRest, mark, nudge, onStore, open, pick, press, reads, rows, rulesPage, sent, share, unit, units, withCaps, withRules, type Rule } from "./rules";
import { step } from "../press/handle";

const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const rule = (over: boolean, at: object, until: object): Rule => ({ kind: "mix", and_when: null, when: onStore("s00", over, at, until, "buttons"), mix: "m2" });
const opened = (rules: Rule[], cap: number | null = 10): Promise<Page> => rulesPage((v) => withCaps({ s00: cap })(withRules(rules)(v)));
/** A new rule on the store, running the first mix. */
const make = (p: Page): FakeEl => {
  press(p.root.querySelector(".rule-make")!);
  const row = rows(p).find((r) => r.classList.contains("open"))!;
  pick(row, "when", "store s00");
  pick(row, "use", `mix ${p.held.view!.mixes[0]!.mix}`);
  return row;
};
const added = (p: Page, row: FakeEl): Promise<unknown[]> => sent(p, () => { press(row.querySelector(".rule-add")!); });

// "under 1 until 100%" is where a new rule starts, and "under 3 until 5" is taps away
const p = await opened([OTHER]);
const mix = p.held.view!.mixes[0]!.mix;
let row = make(p);
assert.deepEqual(await added(p, row), all([{ kind: "mix", and_when: null, when: onStore("s00", false, units(1), share(100)), mix }, OTHER]));
assert.equal(atRest(rows(p)[0]!)[2], "under 1 until 100%");
row = make(p);
nudge(row, "at", "more");
nudge(row, "at", "more");
unit(row, "until", "units");
for (let n = 0; n < 5; n++) nudge(row, "until", "less");
const [set] = await added(p, row) as { rules: unknown[] }[];
assert.deepEqual(set!.rules[1], { kind: "mix", and_when: null, when: onStore("s00", false, units(3), units(5)), mix });
assert.equal(atRest(rows(p)[1]!)[2], "under 3 until 5");

// a store that grows: the number stays as it is, the percent grows with it
const grows = await opened([rule(false, units(2), units(5)), rule(false, units(2), share(50))]);
const before = grows.server.open.bind(grows.server);
grows.server.act = () => before().then((got) => changed(got, (v) => withCaps({ s00: 20 })(v)));
const untils = async (): Promise<string[][]> => rows(grows).slice(0, 2).map((r) => { open(r); return reads(r, "until"); });
assert.deepEqual(await untils(), [["5", "50%", "units"], ["5", "50%", "share"]]);
step(rows(grows)[1]!, -1);
await wait(20);
assert.deepEqual(await untils(), [["5", "25%", "units"], ["10", "50%", "share"]]);
