// Next on the Rules tab (SC75): one row with its count in the player's own day, right before otherwise, that opens in place to the
// list Tasks has, with no way to add to it there.
import assert from "node:assert/strict";
import type { FakeEl } from "../../../fake-dom";
import { choose, wait, type Page } from "../../page";
import { onStore, onScreen, press, rulesPage, sent, share, units, withRules, type Rule, type View } from "../rules";

const MIX: Rule = { kind: "mix", and_when: null, when: onStore("s00", false, units(1), share(100), "buttons"), mix: "m2" };
const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };

const up = (rules: Rule[], change: (v: View) => View = (v) => v): Promise<Page> => rulesPage((v) => change(withRules(rules)(v)));
const list = (p: Page): FakeEl[] => p.root.querySelector(".rule-list")!.children;
const order = (p: Page): string[] => list(p).map((li) => (li.classList.contains("rule-next") ? "next" : "rule"));
const next = (p: Page): FakeEl => p.root.querySelector(".rule-next")!;

let p = await up([MIX, OTHER]);
assert.deepEqual(order(p), ["rule", "next", "rule"]);
const head = next(p).querySelector(".tq-line")!;
assert.deepEqual([head.querySelector("b")!.textContent, head.querySelector(".tq-n")!.textContent], ["Next", "3"]);
assert.equal(onScreen(next(p).querySelector(".tq-body")!), false);

press(head);
await wait();
assert.equal(onScreen(next(p).querySelector(".tq-body")!), true);
assert.equal(next(p).querySelectorAll(".tq-row").length, 3);
assert.equal(onScreen(next(p).querySelector(".tq-foot")!), false, "no second way to add");
assert.equal((await sent(p, () => { press(next(p).querySelector(".tq-side")!); })).length, 1);

// no otherwise rule, and no mix for it: last
p = await up([MIX], (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, active: null })) }));
assert.deepEqual(order(p), ["rule", "next"]);

// nothing can wait yet: no row
p = await up([MIX, OTHER], (v) => ({ ...v, queued: [], queued_on: null, mixes: v.mixes.slice(0, 1), cards: v.cards.map((c) => ({ ...c, queue_as: null })) }));
assert.deepEqual(order(p), ["rule", "rule"]);

// somebody else's day has no Next
p = await up([MIX, OTHER]);
choose(p, ".rules-page .head-pick", p.held.view!.days[1]!.owner);
await wait();
assert.deepEqual(order(p).includes("next"), false);
