// The day's rules changed in place (SC75): opened one at a time, moved, taken out and their marks set, each by one action with the whole list
// and no name. A store holds 200. The first rule is from an old save and has amounts.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, type Page } from "../page";
import { all, atRest, ITEM, mark, nudge, onScreen, onStore, open, press, reads, rows, rulesPage, sent, share, type, unit, units, withRules, type Rule } from "./rules";

const HELD: Rule[] = [
  { kind: "mix", and_when: null, when: onStore("s01", false, units(2), units(4), "red paint"), mix: "m2" },
  { kind: "tap", and_when: null, when: onStore("s01", true, share(45), share(35), "red paint"), card: "c01", name: "Paint" },
  { kind: "mix", and_when: null, when: { kind: "season", season_id: "wet", name: "The long wet" }, mix: "m1" },
  { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" },
];
/** As the page sends them: no name on a card, a store or a season. */
const [low, high, wet, other] = HELD.map((r) => ({ ...r, ...(r.kind === "tap" ? { name: null } : {}), when: r.when.kind === "otherwise" ? r.when : { ...r.when, name: null } })) as [Rule, Rule, Rule, Rule];
const lowAt = (at: object, until: object): object => ({ ...low, when: onStore("s01", false, at, until) });
const opened = (rules: Rule[] = HELD): Promise<Page> => rulesPage(withRules(rules));
const part = (p: Page, row: number, selector: string): FakeEl => rows(p)[row]!.querySelector(selector)!;
const openRows = (p: Page): number[] => rows(p).flatMap((r, i) => (r.classList.contains("open") ? [i] : []));

// one is open at a time, its arrow shuts it, and so does Escape, which leaves the keyboard on it
let p = await opened();
assert.equal(part(p, 0, ".rule-tap").getAttribute("aria-expanded"), "false");
assert.equal(part(p, 0, ".rule-to").getAttribute("aria-hidden"), "true");
open(rows(p)[0]!);
assert.equal(fakeDocument.activeElement, part(p, 0, ".rule-close"));
assert.equal(part(p, 0, ".rule-close").getAttribute("aria-expanded"), "true");
open(rows(p)[1]!);
assert.deepEqual(openRows(p), [1]);
part(p, 1, ".queue-up").dispatchEvent(Object.assign(new FakeEvent("keydown"), { key: "Escape" }));
assert.deepEqual([openRows(p), fakeDocument.activeElement], [[], part(p, 1, ".rule-tap")]);
open(rows(p)[1]!);
press(part(p, 1, ".rule-close"));
assert.deepEqual(openRows(p), []);

// Escape in a sheet is the sheet's: the rule behind it stays open, and the platform still gets the key that shuts the dialog
open(rows(p)[1]!);
for (const which of [".rule-when", ".rule-and", ".rule-use"]) {
  press(part(p, 1, which));
  const gone = Object.assign(new FakeEvent("keydown"), { key: "Escape" });
  part(p, 1, which).parentNode!.querySelector(".mix-tile")!.dispatchEvent(gone);
  assert.deepEqual([openRows(p), gone.defaultPrevented], [[1], false], which);
  part(p, 1, which).parentNode!.querySelector("dialog")!.close();
}
press(part(p, 1, ".rule-close"));

// a closed row on a phone at 200% text keeps room for its name: what stands beside it grows no wider than the screen allows
assert.ok(/\.rule-row:not\(\.open\) \.rule-line \{[^}]*min\(5\.7rem, 32vw\) min\(\.5rem, 10px\);[^}]*padding-inline: min\(1rem, 16px\)/.test(readFileSync("src/reset/css/rules.css", "utf8")));
// and opened there, what it runs stands under what it waits on
assert.ok(/@container \(max-width: 16em\) \{[^@]*\.rule-to \+ \.rule-choose \{ grid-column: 2; grid-row: 2; \}/.test(readFileSync("src/reset/css/rules.css", "utf8")));

// up and down say which way they go
const styled = readFileSync("src/reset/css/rules.css", "utf8");
assert.ok(/:is\(\.queue-up, \.queue-down\)::before \{ content: ""/.test(styled));
assert.ok(/\.queue-down::before \{[^}]*rotate\(225deg\)/.test(styled));

// moved and deleted, the whole list each time. The one that moved stays open, with the keyboard on the button that moved it
open(rows(p)[0]!);
const down = part(p, 0, ".queue-down");
down.focus();
assert.deepEqual(await sent(p, () => { press(down); }), all([high, low, wet, other]));
assert.deepEqual([openRows(p), fakeDocument.activeElement === down], [[1], true]);
assert.deepEqual(await sent(p, () => { press(part(p, 1, ".queue-up")); }), all([low, high, wet, other]));
assert.deepEqual(await sent(p, () => { press(part(p, 0, ".queue-up")); }), [], "the first has nowhere to go");
assert.equal(part(p, 0, ".queue-up").getAttribute("aria-disabled"), "true");
open(rows(p)[3]!);
assert.equal(part(p, 3, ".queue-down").getAttribute("aria-disabled"), "true");
assert.deepEqual([".queue-up", ".queue-down"].map((c) => part(p, 3, c).getAttribute("aria-label")), ["Move up", "Move down"]);
open(rows(p)[1]!);
assert.equal(part(p, 1, ".rule-out").textContent, "Delete");
assert.deepEqual(await sent(p, () => { press(part(p, 1, ".rule-out")); }), all([low, wet, other]));

// otherwise stays last (SC75): the rule above it has no way down, and it has no way up
p = await opened();
open(rows(p)[2]!);
assert.equal(part(p, 2, ".queue-down").getAttribute("aria-disabled"), "true");
assert.deepEqual(await sent(p, () => { press(part(p, 2, ".queue-down")); }), []);
open(rows(p)[3]!);
assert.equal(part(p, 3, ".queue-up").getAttribute("aria-disabled"), "true");

// Delete: the keyboard goes to the rule that takes the place, and after the last one to "New rule"
p = await opened();
open(rows(p)[1]!);
await sent(p, () => { press(part(p, 1, ".rule-out")); });
assert.equal(fakeDocument.activeElement, part(p, 1, ".rule-tap"));
open(rows(p)[2]!);
await sent(p, () => { press(part(p, 2, ".rule-out")); });
assert.equal(fakeDocument.activeElement, p.root.querySelector(".rule-make"));

// only a store's rule has marks
p = await opened();
for (const [row, has] of [[0, true], [1, true], [2, false], [3, false]] as const) {
  open(rows(p)[row]!);
  assert.equal(onScreen(mark(rows(p)[row]!, "at")), has, `row ${row}`);
}

// typed, with a comma or a point, in the unit that has the ring. What isn't a number sends nothing and is put back
open(rows(p)[0]!);
assert.deepEqual(reads(rows(p)[0]!, "at"), ["2", "1%", "units"]);
assert.deepEqual(await sent(p, () => { type(rows(p)[0]!, "at", "1,5"); }), all([lowAt(units(1.5), units(4)), high, wet, other]));
assert.deepEqual(await sent(p, () => { type(rows(p)[0]!, "at", "lots"); }), []);
assert.deepEqual(reads(rows(p)[0]!, "at"), ["1.5", "1%", "units"]);
assert.equal(mark(rows(p)[0]!, "at").querySelector(".rule-type")!.hidden, true);

// minus and plus: steps one after another read at once, and what follows the first goes as one change
p = await opened();
open(rows(p)[0]!);
const steps = await sent(p, () => {
  for (const way of ["more", "more", "more", "less"] as const) nudge(rows(p)[0]!, "until", way);
  assert.equal(reads(rows(p)[0]!, "until")[0], "6", "it reads at once");
});
assert.deepEqual(steps, [5, 6].flatMap((n) => all([lowAt(units(2), units(n)), high, wet, other]) as unknown[]));

// a tap on the other unit keeps the same place as that one
assert.deepEqual(await sent(p, () => { unit(rows(p)[0]!, "until", "share"); }), all([lowAt(units(2), share(3)), high, wet, other]));
assert.deepEqual(reads(rows(p)[0]!, "until"), ["6", "3%", "share"]);

// a limit that doubles moves the amount beside a share, and the share beside an amount
const larger = await opened();
open(rows(larger)[0]!);
assert.deepEqual(reads(rows(larger)[0]!, "until"), ["4", "2%", "units"]);
const was = larger.server.open.bind(larger.server);
larger.server.act = () => was().then((got) => changed(got, (v) => ({ ...v, stores: v.stores.map((s) => (s.store === "s01" ? { ...s, cap: 400 * ITEM } : s)) })));
await sent(larger, () => { press(part(larger, 0, ".queue-down")); });
open(rows(larger)[0]!);
assert.deepEqual(reads(rows(larger)[0]!, "until"), ["4", "1%", "units"]);
open(rows(larger)[1]!);
assert.deepEqual(reads(rows(larger)[1]!, "until"), ["140", "35%", "share"]);
assert.equal(atRest(rows(larger)[2]!)[1], "The long wet");

// no answer: the line says so
p.server.act = () => Promise.reject(new Error("no network"));
await sent(p, () => { press(part(p, 0, ".queue-down")); });
assert.equal(p.root.querySelector(".mix-rules > .refused")!.textContent, "The game didn't answer. What you did may not have been saved.");

// a side tapped while a step is on its way is what is kept
p = await opened();
open(rows(p)[0]!);
const sides = await sent(p, () => {
  nudge(rows(p)[0]!, "until", "more");
  press(part(p, 0, ".rule-over"));
});
assert.deepEqual(sides.at(-1), (all([{ ...low, when: onStore("s01", true, share(100), share(50)) }, high, wet, other]) as unknown[])[0]);
assert.equal(sides.length, 2);
