// A new rule (SC75): a store, a side, its two marks and what it runs, put in before the "otherwise" rule. The stores hold 200.
import assert from "node:assert/strict";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openStores, wait, type Page } from "../page";
import { all, mark, nudge, offered, onScreen, onStore, open, pick, picked, press, reads, rows, rulesPage, sent, share, units, withCaps, withRules, type Rule } from "./rules";

const WET: Rule = { kind: "mix", and_when: null, when: { kind: "season", season_id: "wet", name: "The long wet" }, mix: "m1" };
const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const bareWet = { ...WET, when: { ...WET.when, name: null } };

/** Taps "New rule" and gives the rule that is being made. */
const make = (p: Page): FakeEl => {
  press(p.root.querySelector(".rule-make")!);
  return rows(p).find((r) => r.classList.contains("open"))!;
};
const add = (p: Page, row: FakeEl): Promise<unknown[]> => sent(p, () => { press(row.querySelector(".rule-add")!); });
const both = (row: FakeEl): string[][] => [reads(row, "at"), reads(row, "until")];
/** A new rule on this store, running this mix. */
const onFirst = (p: Page, store: string): FakeEl => {
  const row = make(p);
  pick(row, "when", `store ${store}`);
  pick(row, "use", `mix ${p.held.view!.mixes[0]!.mix}`);
  return row;
};

const p = await rulesPage(withRules([WET, OTHER]));
const view = p.held.view!;
const [first, second] = view.stores.map((s) => s.store);
let row = onFirst(p, first!);
assert.deepEqual(both(row), [["1", "1%", "units"], ["200", "100%", "share"]], "under 1 until 100%");
press(row.querySelector(".rule-over")!);
assert.deepEqual(both(row), [["200", "100%", "share"], ["100", "50%", "share"]]);
press(row.querySelector(".rule-under")!);
assert.deepEqual(both(row), [["1", "1%", "units"], ["200", "100%", "share"]]);
assert.deepEqual([".rule-add", ".rule-back", ".rule-out", ".rule-close"].map((c) => onScreen(row.querySelector(c)!)), [true, true, false, false]);
assert.equal(row.querySelector(".rule-handle"), null, "the new rule has no place yet, so no handle");
assert.deepEqual(await add(p, row), all([bareWet, { kind: "mix", and_when: null, when: onStore(first!, false, units(1), share(100)), mix: view.mixes[0]!.mix }, OTHER]));
assert.ok(rows(p).every((r) => !r.classList.contains("open")), "it is a row like the others");
assert.equal(fakeDocument.activeElement, rows(p)[1]!.querySelector(".rule-tap"), "with the keyboard on it");

// a card to tap, another store, the other side
row = make(p);
pick(row, "when", `store ${first}`);
pick(row, "when", `store ${second}`);
press(row.querySelector(".rule-over")!);
pick(row, "use", "tap c01");
const added = await add(p, row) as { rules: unknown[] }[];
assert.deepEqual(added[0]!.rules[2], { kind: "tap", and_when: null, when: onStore(second!, true, share(100), share(50)), card: "c01", name: null });

// Back puts it away, with nothing sent, and the next one starts afresh
row = onFirst(p, first!);
press(row.querySelector(".rule-over")!);
assert.deepEqual(await sent(p, () => { press(row.querySelector(".rule-back")!); }), []);
assert.ok(rows(p).every((r) => !r.classList.contains("open")));
assert.equal(fakeDocument.activeElement, p.root.querySelector(".rule-make"));
assert.deepEqual(reads(onFirst(p, first!), "at"), ["1", "1%", "units"]);

// none yet: the list is there to make one, and it is the only rule
const none = await rulesPage(withRules([]));
row = onFirst(none, first!);
nudge(row, "at", "more");
assert.deepEqual(await add(none, row), all([{ kind: "mix", and_when: null, when: onStore(first!, false, units(2), share(100)), mix: view.mixes[0]!.mix }]));

// a store with no limit has numbers alone, and starts at under 1 until 2
const loose = await rulesPage((v) => withCaps({ [first!]: null })(withRules([])(v)));
assert.ok(loose.root.querySelector(".rule-make"));
row = make(loose);
assert.ok(offered(row, "when").includes(`store ${first}`));
pick(row, "when", `store ${first}`);
assert.deepEqual(both(row), [["1", "", "units"], ["2", "", "units"]]);
assert.ok(!onScreen(mark(row, "at").querySelector(".rule-in-share")!));

// no room: the line says so, and nothing is offered
const full = await rulesPage(withRules(Array.from({ length: 200 }, () => OTHER)));
assert.equal(full.root.querySelector(".rule-make")!.hidden, true);
assert.equal(full.root.querySelector(".rule-full")!.hidden, false);
assert.equal(full.root.querySelector(".rule-full")!.textContent, "There's no room for another rule.");

// one the server doesn't take: the list has not grown, and there is no row to go to
const deaf = await rulesPage(withRules([]));
deaf.server.act = (body) => { deaf.server.asked.push(body); return deaf.server.open(); };
assert.equal((await add(deaf, onFirst(deaf, first!))).length, 1);

/** Opens the first store's row that offers "New rule", and takes it. */
const fromStore = async (p: Page): Promise<string> => {
  openStores(p.root);
  const top = p.root.querySelector(".store-top")!;
  const id = top.parent!.dataset["store"]!;
  press(top);
  press(top.parent!.querySelector(".rate-new button")!);
  await wait();
  return id;
};
const stocked = await rulesPage(withRules([WET, OTHER]));
const taken = await fromStore(stocked);
const filled = rows(stocked).find((r) => r.classList.contains("open"))!;
assert.equal(picked(filled, "when"), `store ${taken}`, "with the store filled in");
assert.equal(fakeDocument.activeElement?.closest(".rule-row"), filled);
assert.equal(picked(filled, "use"), "", "what it runs is still the player's to pick");

// with no room for another, "New rule" leads to the list and makes none
const crammed = await rulesPage(withRules(Array.from({ length: 200 }, () => OTHER)));
await fromStore(crammed);
assert.ok(rows(crammed).every((r) => !r.classList.contains("open")));

// a tap on a rule that is there shuts the new one, which is gone
const two = await rulesPage(withRules([WET, OTHER]));
make(two);
open(rows(two)[0]!);
assert.equal(rows(two).length, 2);
