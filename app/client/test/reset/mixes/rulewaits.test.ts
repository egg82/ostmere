// A new rule that waits on a need (SC75): no side and no levels, and it runs a mix or a card that meets that need.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, wait, type Page, choose, pickerAt } from "../page";

const OTHER: Wire["Day"]["rules"][number] = { kind: "mix", when: { kind: "otherwise" }, mix: "m1" };
const NEEDS: Wire["View"]["rule_needs"] = [
  { need: "n01", name: "damp", met_by: [{ id: "c02", name: "Repaint the long fence" }, { id: "c03", name: "Repaint the boat" }] },
  { need: "n02", name: "cold", met_by: [{ id: "c04", name: "Repaint the green door" }] },
];

const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const opened = async (change: (view: Wire["View"]) => Wire["View"]): Promise<Page> => {
  const p = await page(["largest_mix"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), change);
    server.act = (body) => { server.asked.push(body); return server.open(); };
  });
  press(p.root.querySelector('.tab[data-tab="rules"]')!);
  await wait();
  return p;
};
const needy = (needs = NEEDS, rules: Wire["Day"]["rules"] = [OTHER]) => (v: Wire["View"]): Wire["View"] =>
  ({ ...v, rule_needs: needs, days: v.days.map((d, i) => (i ? d : { ...d, passed: [], rules })) });
const one = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;
const offered = (p: Page, selector: string): string[] => pickerAt(p, selector).offered;
const value = (p: Page, selector: string): string => pickerAt(p, selector).value;
const levelled = (p: Page): boolean[] => [".rule-side", ".rule-level", ".rule-until"].map((c) => {
  for (let n: FakeEl | null = one(p, c); n; n = n.parentElement) if (n.hidden) return false;
  return true;
});
const sent = async (p: Page, at: string | FakeEl): Promise<unknown[]> => {
  const before = p.server.asked.length;
  press(typeof at === "string" ? one(p, at) : at);
  await wait(20);
  return p.server.asked.slice(before).map((a) => a.action);
};
const all = (rules: unknown[]): unknown => [{ kind: "set_rules", owner: "player", rules }];
const waits = (need: string): object => ({ kind: "need", need, name: null });

const p = await opened(needy());
const view = p.held.view!;
const stores = view.stores.map((s) => s.store);
const mixes = view.mixes.map((m) => `mix ${m.mix}`);
const taps = view.cards.filter((c) => c.queue_as !== null).map((c) => `tap ${c.card}`);
press(one(p, ".rule-make"));
assert.deepEqual(offered(p, ".rule-store"), [...stores, "need n01", "need n02"], "the needs come after the stores, by name");
assert.deepEqual(pickerAt(p, ".rule-store").options.slice(-2).map((o) => o.textContent), ["damp", "cold"]);
assert.deepEqual([value(p, ".rule-store"), levelled(p)], [stores[0], [true, true, true]]);

choose(p, ".rule-store", "need n01");
assert.deepEqual(levelled(p), [false, false, false], "a need has its own levels");
assert.deepEqual(offered(p, ".rule-use"), [...mixes, "tap c02", "tap c03"]);
assert.equal(value(p, ".rule-use"), "tap c02", "the card that meets it stands picked");
choose(p, ".rule-use", mixes[1]!);
assert.equal(value(p, ".rule-use"), mixes[1], "and another choice stays");
choose(p, ".rule-store", "need n02");
assert.equal(value(p, ".rule-use"), "tap c04");

choose(p, ".rule-store", stores[0]!);
assert.deepEqual(levelled(p), [true, true, true]);
assert.deepEqual(offered(p, ".rule-use"), [...mixes, ...taps]);
choose(p, ".rule-use", "tap c01");
choose(p, ".rule-store", "need n01");
choose(p, ".rule-use", mixes[0]!);
assert.deepEqual(await sent(p, ".rule-add"), all([{ kind: "mix", when: waits("n01"), mix: view.mixes[0]!.mix }, OTHER]));

press(one(p, ".rule-make"));
choose(p, ".rule-store", "need n02");
assert.deepEqual(await sent(p, ".rule-add"), all([{ kind: "tap", when: waits("n02"), card: "c04", name: null }, OTHER]));

// a need that goes takes the choice back to the first
press(one(p, ".rule-make"));
choose(p, ".rule-store", "need n02");
p.held.view!.rule_needs = [NEEDS[0]!];
choose(p, ".rule-side", "over");
assert.deepEqual([value(p, ".rule-store"), levelled(p)], [stores[0], [true, true, true]]);

// no store has a limit: a need is enough, and its card stands picked as the form opens
const loose = await opened((v) => needy()({ ...v, stores: v.stores.map((s) => ({ ...s, cap: null })) }));
assert.ok(loose.root.querySelector(".rule-make"), "a need is enough to make a rule");
assert.equal(one(loose, ".rule-new").hidden, false);
press(one(loose, ".rule-make"));
assert.deepEqual([offered(loose, ".rule-store"), value(loose, ".rule-use"), levelled(loose)], [["need n01", "need n02"], "tap c02", [false, false, false]]);

// only the player's day taps a card
const theirs = await opened((v) => ({ ...needy()(v), days: [v.days[0]!, { ...v.days[0]!, owner: "w01", name: "Wren", rules: [] }] }));
choose(theirs, ".head-pick", "w01");
press(one(theirs, ".rule-make"));
choose(theirs, ".rule-store", "need n01");
assert.deepEqual([offered(theirs, ".rule-use"), value(theirs, ".rule-use")], [mixes, mixes[0]]);

// a rule on a need moves and goes by its menu, and has no level to set
const tap = { kind: "tap" as const, when: { kind: "need" as const, need: "n01", name: "damp" }, card: "c02", name: "Repaint the long fence" };
const listed = await opened(needy(NEEDS, [OTHER, tap]));
const row = listed.root.querySelectorAll(".rule-row")[1]!;
assert.equal(row.querySelector(".rule-set"), null);
press(row.querySelector(".rule-handle")!);
assert.deepEqual(await sent(listed, row.querySelector(".rule-up")!), all([{ ...tap, when: waits("n01"), name: null }, OTHER]));
