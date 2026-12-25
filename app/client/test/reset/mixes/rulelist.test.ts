// The day's rules on the mix page (SC75): every rule in its place, a tap rule by the card's name, a passed one marked.
// The store holds 200. The first rule is from an old save, with amounts of 2 and 4, and the last has shares.
import assert from "node:assert/strict";
import { FakeEvent } from "../../fake-dom";
import { changed, page, wait } from "../page";

const p = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, passed: [3], rules: d.rules.map((r) => (r.when.kind === "store" && r.when.comes_on.kind === "units"
    ? { ...r, when: { ...r.when, comes_on: { kind: "units", units: 2 * 3_600_000 }, lets_go: { kind: "units", units: 4 * 3_600_000 } } } : r)) })) }));
});
p.root.querySelector('.tab[data-tab="rules"]')!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
const rows = p.root.querySelectorAll(".rule-row").map((r) => r.querySelectorAll(".heard-only, .rule-passed").map((s) => s.textContent));
assert.equal(rows.length, 4);
assert.deepEqual(rows[0], ["Under 1% red paint, until 2%: Sundays"]);
assert.deepEqual(rows[1], ["The long wet: Weekdays, with the long fence"]);
assert.ok(/^Otherwise: /.test(rows[2]![0]!));
assert.deepEqual(rows[3], ["Under 25% red paint, until 75%: Repaint the north shed (2)",
  "Repaint the north shed (2) can't run, so this rule is passed over."]);

// an old rule's amount may be more than there is room for: it reads as full
const past = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules: d.rules.map((r) => (r.when.kind === "store" && r.when.comes_on.kind === "units"
    ? { ...r, when: { ...r.when, lets_go: { kind: "units", units: 1_000_000 * 3_600_000 } } } : r)) })) }));
});
past.root.querySelector('.tab[data-tab="rules"]')!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
const over = past.root.querySelector(".rule-row")!;
assert.deepEqual([Reflect.get(over.querySelector(".rule-until")!, "value"), over.querySelectorAll(".rule-amount").at(-1)!.textContent], ["100", "(200)"]);

// with no limit to read them against, an old rule's amounts are read as they are, and there is nothing to set
const loose = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => ({ ...v, stores: v.stores.map((s) => ({ ...s, cap: null })), days: v.days.map((d, i) => (i ? d : { ...d, rules: d.rules.map((r) => (r.when.kind === "store" && r.when.comes_on.kind === "units"
    ? { ...r, when: { ...r.when, comes_on: { kind: "units", units: 2 * 3_600_000 }, lets_go: { kind: "units", units: 4 * 3_600_000 } } } : r)) })) }));
});
loose.root.querySelector('.tab[data-tab="rules"]')!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
const [old, , , share] = loose.root.querySelectorAll(".rule-row");
assert.equal(old!.querySelector(".heard-only")!.textContent, "Under 2 red paint, until 4: Sundays");
assert.equal(old!.querySelector(".rule-set"), null);
assert.deepEqual([Reflect.get(share!.querySelector(".rule-level")!, "value"), share!.querySelector(".rule-amount")!.hidden], ["25", true]);

// a rule that waits on a need, with a mix and with a card, has no level to set
const needy = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  const when = { kind: "need", need: "n01", name: "damp" } as const;
  server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, passed: [], rule_on: 0,
    rules: [{ kind: "mix", when, mix: v.mixes[0]!.mix }, { kind: "tap", when, card: "c1", name: "Shake out the blankets" }] })) }));
});
needy.root.querySelector('.tab[data-tab="rules"]')!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
const waits = needy.root.querySelectorAll(".rule-row");
assert.deepEqual(waits.map((r) => r.querySelector(".heard-only")!.textContent), ["When damp: Weekdays, with the long fence, until it's met", "When damp: Shake out the blankets, until it's met"]);
assert.deepEqual(waits.map((r) => r.querySelector(".rule-set")), [null, null]);
