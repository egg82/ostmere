// A new rule (SC75): a store, a side of a level, where it lets go and what it does, put in before the "otherwise" rule.
// Its levels are percents, and are sent as shares: the first two stores hold 200.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, wait, type Page } from "../page";

const WET: Wire["Day"]["rules"][number] = { kind: "mix", when: { kind: "season", season_id: "wet", name: "The long wet" }, mix: "m1" };
const OTHER: Wire["Day"]["rules"][number] = { kind: "mix", when: { kind: "otherwise" }, mix: "m1" };
const bareWet = { ...WET, when: { ...WET.when, name: null } };

const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const opened = async (rules: Wire["Day"]["rules"]): Promise<Page> => {
  const p = await page(["largest_mix"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, passed: [], rules })) }));
    server.act = (body) => { server.asked.push(body); return server.open(); };
  });
  press(p.root.querySelector('.tab[data-tab="rules"]')!);
  await wait();
  return p;
};
const one = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;
const put = (p: Page, selector: string, value: string, event = "change"): void => {
  Object.assign(one(p, selector), { value });
  one(p, selector).dispatchEvent(new FakeEvent(event));
};
const added = async (p: Page): Promise<unknown[]> => {
  const before = p.server.asked.length;
  press(one(p, ".rule-add"));
  await wait(20);
  return p.server.asked.slice(before).map((a) => a.action);
};
const all = (rules: unknown[]): unknown => [{ kind: "set_rules", owner: "player", rules }];
const stored = (over: boolean, level: number, until: number, store: string): object =>
  ({ kind: "store", store, name: null, over, comes_on: { kind: "share", share: level * 100 }, lets_go: { kind: "share", share: until * 100 } });

const p = await opened([WET, OTHER]);
const view = p.held.view!;
const [first, second] = view.stores.map((s) => s.store);
press(one(p, ".rule-make"));
const levels = (p: Page): unknown[] => [".rule-level", ".rule-until"].map((c) => Reflect.get(one(p, c), "value"));
assert.deepEqual(levels(p), ["25", "75"], "today's start");
put(p, ".rule-side", "over");
assert.deepEqual(levels(p), ["100", "50"]);
put(p, ".rule-side", "under");
put(p, ".rule-level", "80");
assert.deepEqual(levels(p), ["80", "80"], "it never lets go before it starts");
put(p, ".rule-level", "1");
put(p, ".rule-until", "2");
assert.deepEqual(await added(p), all([bareWet, { kind: "mix", when: stored(false, 1, 2, first!), mix: view.mixes[0]!.mix }, OTHER]));
assert.equal(p.root.querySelector(".rule-add"), null, "the form is put away");

// a card to tap, the other store, the other side: the two levels stay in order
press(one(p, ".rule-make"));
put(p, ".rule-store", second!);
put(p, ".rule-level", "1");
put(p, ".rule-until", "2");
put(p, ".rule-side", "over");
put(p, ".rule-use", "tap c01");
assert.deepEqual(await added(p), all([bareWet, { kind: "tap", when: stored(true, 1, 1, second!), card: "c01", name: null }, OTHER]));

press(one(p, ".rule-make"));
assert.equal(Reflect.get(one(p, ".rule-level"), "value"), "100", "a new form starts afresh, on the side last picked");
press(one(p, ".rule-back"));
assert.equal(p.root.querySelector(".rule-add"), null);

// none yet: the list is there to make one, and it is the only rule
const none = await opened([]);
press(one(none, ".rule-make"));
press(one(none, ".level-more"));
assert.deepEqual(await added(none), all([{ kind: "mix", when: stored(false, 30, 75, first!), mix: view.mixes[0]!.mix }]));

// full is all of it: the server has it come on there
const whole = await opened([]);
press(one(whole, ".rule-make"));
put(whole, ".rule-side", "over");
assert.deepEqual(await added(whole), all([{ kind: "mix", when: stored(true, 100, 50, first!), mix: view.mixes[0]!.mix }]));

// a store with no limit has no percent, and isn't offered
const loose = await opened([]);
loose.held.view!.stores[0]!.cap = null;
press(one(loose, ".rule-make"));
const offered = one(loose, ".rule-store").querySelectorAll("option").map((o) => Reflect.get(o, "value"));
assert.ok(!offered.includes(first!) && offered.includes(second!));

// no room: the line says so, and nothing is offered
const full = await opened(Array.from({ length: 200 }, () => OTHER));
assert.equal(full.root.querySelector(".rule-make"), null);
assert.equal(one(full, ".rule-new").textContent, "There's no room for another rule.");

// after Add the keyboard is on the new rule
const added2 = await opened([WET, OTHER]);
added2.server.act = (body) => {
  const { rules } = body.action as Extract<typeof body.action, { kind: "set_rules" }>;
  return added2.server.open().then((got) => changed(got, (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules })) })));
};
press(one(added2, ".rule-make"));
await added(added2);
assert.equal(added2.root.querySelectorAll(".rule-row").length, 3);
assert.equal(fakeDocument.activeElement, added2.root.querySelectorAll(".rule-row")[1]);
