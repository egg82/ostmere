// The note about a mark (rule_mark, SC53): it waits until a rule on a store is open, and holds back no other note meanwhile.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { pressed, upNote, wait, type Page } from "../page";
import { onScreen, onStore, open, press, rows, rulesPage, share, units, withRules, type Rule, type View } from "./rules";

const note = (line: string, id: string): Wire["Note"] => ({ line, text: `About ${id}.`, beside: { to: "part", id }, links: [], leads: null });
const MARK = note("mark", "rule_mark"), COMING = note("coming", "coming");
const RULES: Rule[] = [
  { kind: "mix", and_when: null, when: { kind: "need", need: "n01", name: "damp" }, mix: "m1" },
  { kind: "mix", and_when: null, when: onStore("s00", false, units(1), share(100), "buttons"), mix: "m2" },
];
const noted = (notes: Wire["Note"][]): Promise<Page> =>
  rulesPage((v: View) => ({ ...withRules(RULES)(v), coming: { at: v.at + 3600, later: false }, notes }));

/** Lays out what is on screen of each: nothing else has a size, as nothing hidden has in a browser. */
async function inSight(p: Page, ...selectors: string[]): Promise<void> {
  for (const n of p.root.querySelectorAll("*")) n.rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
  for (const n of selectors.flatMap((s) => p.root.querySelectorAll(s)).filter(onScreen)) n.rect = { left: 10, top: 100, width: 100, height: 40, right: 110, bottom: 140 };
  await pressed();
}
const marked = (p: Page): FakeEl[] => p.root.querySelectorAll(".noted");

// first in line, it holds nothing back while no rule is open
const behind = await noted([MARK, COMING]);
await inSight(behind, ".rule-two", ".coming-line");
assert.equal(upNote(), "coming");

// it waits through a closed list and a rule with no marks, and stands beside a mark of a rule on a store
const p = await noted([MARK]);
await inSight(p, ".rule-two");
assert.equal(upNote(), null);
open(rows(p)[0]!);
await inSight(p, ".rule-two");
assert.equal(upNote(), null);
open(rows(p)[1]!);
await inSight(p, ".rule-two");
assert.equal(upNote(), "mark");
assert.ok(marked(p).length === 1 && marked(p)[0]!.classList.contains("rule-two"));
assert.ok(!p.server.looked.includes("mark"));

// a tap on a mark is what it is about
press(rows(p)[1]!.querySelector(".rule-in-units")!);
await wait(20);
assert.ok(p.server.looked.includes("mark"));
