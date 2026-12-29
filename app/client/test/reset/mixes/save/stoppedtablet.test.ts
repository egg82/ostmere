// A width with no strip says a stopped mix's first step, and what has run out, where its other talk lines stand: the end of Tasks.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, type Page } from "../../page";

const base = payload<Wire["Shown"]>("first_day").view;
const parts = [{ kind: "card" as const, card: base.cards[1]!.card, share: 10_000, name: base.cards[1]!.name, finished: false }];
const retired = { id: base.cards[1]!.card, name: base.cards[1]!.name, heir: { id: base.cards[2]!.card, name: base.cards[2]!.name } };
const main = { mix: "m", name: "Main", parts, retired: null };
const day = { ...base.days[0]!, active: "m", running: null, job: null, rule_on: null };
const ran = { line: "ran_out:x", text: "Nothing left.", voice: "telling" as const, person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, reply: true, unheard: true };

const up = (change: Partial<Wire["View"]>): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: () => ({ matches: false, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, opened: null, mixes: [main], days: [day], talk: [], stop_lesson: null, ...change } });
});
const under = (p: Page): string[] => {
  const node = p.root.querySelector(".talk-end")!;
  return node.hidden ? [] : node.children.map((n) => n.textContent);
};
const step = `${retired.name} is over, and ${retired.heir.name} takes its place. Your mix Main has stopped. Open Edit.`;

assert.deepEqual(under(await up({ mixes: [{ ...main, retired }], stop_lesson: "m" })), [step]);
const both = under(await up({ mixes: [{ ...main, retired }], stop_lesson: "m", talk: [ran] }));
assert.equal(both.length, 2);
assert.equal(both[0], step);
assert.equal(both[1]!.includes("Nothing left."), true);
assert.deepEqual(under(await up({ mixes: [{ ...main, retired }] })), []);
assert.deepEqual(under(await up({ stop_lesson: "m" })), []);
