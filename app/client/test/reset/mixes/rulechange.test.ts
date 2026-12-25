// The day's rules changed in place (SC75): moved, taken out and their levels set, each by one action with the whole list and no name.
// A level is a share of what its store can hold, 200 here. The first rule is from an old save and has amounts, until one is set.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, wait, type Page } from "../page";

const Q = 3_600_000;
const HELD: Wire["Day"]["rules"] = [
  { kind: "mix", when: { kind: "store", store: "s01", over: false, comes_on: { kind: "units", units: 2 * Q }, lets_go: { kind: "units", units: 4 * Q }, name: "red paint" }, mix: "m2" },
  { kind: "tap", when: { kind: "store", store: "s01", over: true, comes_on: { kind: "share", share: 450 }, lets_go: { kind: "share", share: 350 }, name: "red paint" }, card: "c00", name: "Paint" },
  { kind: "mix", when: { kind: "season", season_id: "wet", name: "The long wet" }, mix: "m1" },
  { kind: "mix", when: { kind: "otherwise" }, mix: "m1" },
];
/** As the page sends them: no name on a card, a store or a season. */
const [low, high, wet, other] = HELD.map((r) => ({ ...r, ...(r.kind === "tap" ? { name: null } : {}), when: r.when.kind === "otherwise" ? r.when : { ...r.when, name: null } }));
const now = (over: boolean, share: number, until_share: number): object => ({ kind: "store", store: "s01", name: null, over, comes_on: { kind: "share", share }, lets_go: { kind: "share", share: until_share } });

const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const opened = async (): Promise<Page> => {
  const p = await page(["largest_mix"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, passed: [], rules: HELD })) }));
    server.act = (body) => { server.asked.push(body); return open().then((got) => changed(got, (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules: HELD })) }))); };
  });
  press(p.root.querySelector('.tab[data-tab="rules"]')!);
  await wait();
  return p;
};
const rows = (p: Page): FakeEl[] => p.root.querySelectorAll(".rule-row");
const sent = async (p: Page, node: FakeEl, event = "click"): Promise<unknown> => {
  const before = p.server.asked.length;
  if (event === "click") press(node); else node.dispatchEvent(new FakeEvent(event));
  await wait(20);
  return p.server.asked.slice(before).map((a) => a.action);
};
const all = (rules: unknown[]): unknown => [{ kind: "set_rules", owner: "player", rules }];

const p = await opened();
const owner = p.held.view!.days[0]!.owner;
assert.equal(owner, "player");
const at = (row: number, selector: string): FakeEl => rows(p)[row]!.querySelector(selector)!;
assert.deepEqual(await sent(p, at(0, ".rule-down")), all([high, low, wet, other]));
assert.deepEqual(await sent(p, at(2, ".rule-up")), all([low, wet, high, other]));
assert.deepEqual(await sent(p, at(1, ".rule-out")), all([low, wet, other]));
assert.deepEqual(await sent(p, at(0, ".rule-up")), [], "the first has nowhere to go");
assert.deepEqual([at(0, ".rule-up").getAttribute("aria-disabled"), at(3, ".rule-down").getAttribute("aria-disabled")], ["true", "true"]);
assert.ok(at(1, ".rule-out").getAttribute("aria-label")!.startsWith("Delete rule: "));

// the levels, in percent with the amount beside; only a store's rule has them
assert.deepEqual([2, 3].map((i) => rows(p)[i]!.querySelector(".rule-level")), [null, null]);
assert.deepEqual([".rule-level", ".rule-until"].map((c) => Reflect.get(at(0, c), "value")), ["1", "2"]);
assert.deepEqual(rows(p)[0]!.querySelectorAll(".rule-amount").map((n) => n.textContent), ["(2)", "(4)"]);
assert.deepEqual(rows(p)[0]!.querySelectorAll(".rule-number").map((n) => n.textContent), ["%", "%"]);
const type = (row: number, selector: string, to: string): Promise<unknown> => {
  Object.assign(at(row, selector), { value: to });
  return sent(p, at(row, selector), "change");
};
assert.deepEqual(await type(0, ".rule-level", "1,5"), all([{ ...low, when: now(false, 150, 200) }, high, wet, other]));
assert.deepEqual(await type(1, ".rule-until", "1"), all([low, { ...high, when: now(true, 450, 100) }, wet, other]));
// where it lets go is never on the wrong side: the other level follows the one typed
assert.deepEqual(await type(0, ".rule-level", "6"), all([{ ...low, when: now(false, 600, 600) }, high, wet, other]));
assert.deepEqual(await type(1, ".rule-until", "11"), all([low, { ...high, when: now(true, 1100, 1100) }, wet, other]));
assert.deepEqual(await type(0, ".rule-level", "lots"), []);
at(0, ".rule-level").dispatchEvent(new FakeEvent("blur"));
assert.equal(Reflect.get(at(0, ".rule-level"), "value"), "1", "what isn't a number is put back");

// minus and plus go to the next five, and steps one after another are one change
const stepped = async (row: number, ...presses: string[]): Promise<unknown> => {
  const before = p.server.asked.length;
  for (const selector of presses) press(at(row, selector));
  assert.equal(p.server.asked.length, before, "not before the last of them");
  await wait(450);
  return p.server.asked.slice(before).map((a) => a.action);
};
assert.deepEqual(await stepped(0, ".level-more"), all([{ ...low, when: now(false, 500, 500) }, high, wet, other]));
assert.deepEqual(await stepped(0, ".level-more", ".level-more", ".level-more", ".level-less"), all([{ ...low, when: now(false, 1000, 1500) }, high, wet, other]));
assert.deepEqual(await stepped(0, ".level-less"), all([{ ...low, when: now(false, 0, 200) }, high, wet, other]));
assert.deepEqual(await type(1, ".rule-level", "100"), all([low, { ...high, when: now(true, 10_000, 350) }, wet, other]));

// a limit that doubles moves the amount beside a share, and an old rule's percent
const larger = await opened();
const open = larger.server.open.bind(larger.server);
larger.server.act = () => open().then((got) => changed(got, (v) => ({ ...v, stores: v.stores.map((s) => (s.store === "s01" ? { ...s, cap: 400 * Q } : s)) })));
const read = (row: number): unknown[] => [Reflect.get(rows(larger)[row]!.querySelector(".rule-level")!, "value"), rows(larger)[row]!.querySelector(".rule-amount")!.textContent];
assert.deepEqual([read(0), read(1)], [["1", "(2)"], ["4.5", "(9)"]]);
press(rows(larger)[0]!.querySelector(".rule-down")!);
await wait(20);
assert.deepEqual([read(0), read(1)], [["0.5", "(2)"], ["4.5", "(18)"]]);

// no answer: the line says so
p.server.act = () => Promise.reject(new Error("no network"));
await sent(p, at(0, ".rule-down"));
assert.equal(p.root.querySelector(".mix-rules > .refused")!.textContent, "The game didn't answer. What you did may not have been saved.");

// a store's rule is one line: its levels are typed where they are read, and what is heard is the sentence
const line = await opened();
const first = line.root.querySelector(".rule-row")!;
assert.equal(first.querySelector(".heard-only")!.textContent, "Under 1% red paint, until 2%: Sundays");
assert.ok(first.querySelector(".rule-line .rule-level") && first.querySelector(".rule-line .rule-until") && first.querySelector(".rule-line .rule-head"));
assert.equal(first.querySelectorAll(".rule-line i").every((i) => i.getAttribute("aria-hidden") === "true"), true);

// Delete: the keyboard goes to the rule that takes the place, and after the last one to "New rule"
const left = async (rules: Wire["Day"]["rules"], row: number): Promise<{ p: Page }> => {
  const p = await opened();
  p.server.act = (body) => { p.server.asked.push(body); return p.server.open().then((got) => changed(got, (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules })) }))); };
  press(rows(p)[row]!.querySelector(".rule-out")!);
  await wait(20);
  return { p };
};
const mid = await left([HELD[0]!, HELD[2]!, HELD[3]!], 1);
assert.equal(fakeDocument.activeElement, rows(mid.p)[1]);
const end = await left(HELD.slice(0, 3), 3);
assert.equal(fakeDocument.activeElement, end.p.root.querySelector(".rule-make"));

// one handle for a rule: its menu is shut until asked for, one at a time, and Escape or a tap elsewhere shuts it
const m = await opened();
const part = (row: number, selector: string): FakeEl => rows(m)[row]!.querySelector(selector)!;
const shownMenus = (): number[] => rows(m).flatMap((r, i) => (r.querySelector(".rule-menu")!.hidden ? [] : [i]));
assert.deepEqual(rows(m).map((r) => r.querySelectorAll(".rule-tools > button").length), [1, 1, 1, 1]);
assert.deepEqual(shownMenus(), []);
assert.deepEqual([".rule-up", ".rule-down", ".rule-out"].map((c) => part(1, c).textContent), ["Move up", "Move down", "Delete rule"]);
press(part(1, ".rule-handle"));
assert.deepEqual([shownMenus(), part(1, ".rule-handle").getAttribute("aria-expanded")], [[1], "true"]);
assert.equal(fakeDocument.activeElement, part(1, ".rule-up"), "the keyboard goes into the menu");
press(part(2, ".rule-handle"));
assert.deepEqual(shownMenus(), [2], "only one is open");
part(2, ".rule-up").dispatchEvent(Object.assign(new FakeEvent("keydown"), { key: "Escape" }));
assert.deepEqual([shownMenus(), fakeDocument.activeElement], [[], part(2, ".rule-handle")]);
press(part(0, ".rule-handle"));
assert.equal(fakeDocument.activeElement, part(0, ".rule-down"), "not onto what can't be done");
press(m.root.querySelector(".rule-list")!);
assert.deepEqual([shownMenus(), fakeDocument.activeElement], [[], part(0, ".rule-handle")]);
press(part(0, ".rule-handle"));
m.server.act = (body) => { m.server.asked.push(body); return m.server.open().then((got) => changed(got, (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules: [HELD[1]!, HELD[0]!, HELD[2]!, HELD[3]!] })) }))); };
press(part(0, ".rule-down"));
await wait(20);
assert.deepEqual([shownMenus(), fakeDocument.activeElement], [[], part(1, ".rule-handle")], "the handle of the rule that moved");

// the menu lies over everything, under its handle, or above it where the screen ends
const at740 = async (top: number): Promise<FakeEl> => {
  const q = await opened();
  const row = rows(q)[1]!, menu = row.querySelector(".rule-menu")!;
  Object.assign(row.querySelector(".rule-handle")!, { rect: { left: 300, right: 344, top, bottom: top + 44, width: 44, height: 44 } });
  Object.assign(menu, { rect: { left: 0, right: 120, top: 0, bottom: 132, width: 120, height: 132 } });
  press(row.querySelector(".rule-handle")!);
  assert.deepEqual([menu.getAttribute("popover"), menu.onTop], ["manual", true]);
  return menu;
};
assert.deepEqual([(await at740(100)).style["top"], (await at740(100)).style["left"]], ["144px", "224px"]);
assert.equal((await at740(650)).style["top"], "518px");
const shutAgain = await at740(650);
press(shutAgain.querySelector(".rule-down")!);
assert.equal(shutAgain.onTop, false);
