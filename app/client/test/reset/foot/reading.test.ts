// The Reading row of the settings (SC70, SC68, SC79): the text's size, the journal's letters and motion. A choice works as
// it is pressed, is kept on the device, and the pressed button is held where it was.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { chosen } from "../../../src/prefs/choices";
import { follow } from "../../../src/prefs/page";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, pressMore } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId): string => wordIn(view, id);
const sheet = (): FakeEl => fakeDocument.body.querySelector(".sm-sheet")!;
const root = fakeDocument.documentElement;
const scroller = (): FakeEl & { scrollTop: number } => sheet() as FakeEl & { scrollTop: number };

const held = new Map<string, string>(), device = { still: false }, hears: (() => void)[] = [];
// the device's own setting, which a test can turn while the page is open
const p = await page(["quiet"], () => {
  const media = window.matchMedia;
  window.matchMedia = ((query: string) => (query.includes("reduced-motion")
    ? { get matches() { return device.still; }, addEventListener: (_: string, fn: () => void) => { hears.push(fn); } }
    : media(query))) as typeof window.matchMedia;
  follow();   // as the page's entry does, before anything is made
});
const turns = (still: boolean): void => { device.still = still; for (const fn of hears) fn(); };
Object.assign(globalThis, { localStorage: { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } } });
openMore(p.root);
assert.deepEqual(sheet().querySelectorAll(":scope > .sm-row > .sm-head").map((h) => h.children[0]!.textContent).slice(0, 3),
  [word("feedback_open"), word("heading/reading"), word("heading/reminders_heading")]);
openMore(p.root, "reading");
const lines = (): FakeEl[] => sheet().querySelectorAll(".sm-reading > .sm-line");
const units = (n: number): FakeEl[] => lines()[n]!.querySelectorAll(".sm-unit");
const pressed = (n: number): string[] => units(n).filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.textContent);
assert.deepEqual(lines().map((l) => l.querySelector(".sm-lab")!.textContent), [word("text_size"), word("journal"), word("motion")]);
assert.deepEqual(units(0).map((b) => b.textContent), [word("size_normal"), word("size_large"), word("size_larger")]);
assert.deepEqual(units(1).map((b) => b.textContent), [word("by_hand"), word("by_type")]);
assert.deepEqual(units(2).map((b) => b.textContent), [word("turn_on"), word("turn_off")]);
assert.deepEqual([0, 1, 2].map(pressed), [[word("size_normal")], [word("by_hand")], [word("turn_on")]]);
assert.deepEqual(chosen(), {}, "a look at the row chose something");
turns(true);
assert.deepEqual(pressed(2), [word("turn_off")], "the device asked for less while the row was open, and it doesn't say so");
turns(false);
assert.deepEqual(pressed(2), [word("turn_on")]);

// the text grows under the button: the sheet moves so that it doesn't
const larger = units(0)[2]!;
const at = (top: number): FakeEl["rect"] => ({ left: 250, top, width: 70, height: 44, right: 320, bottom: top + 44 });
larger.rect = at(300);
sheet().rect = { left: 0, top: 200, width: 360, height: 480, right: 360, bottom: 680 };
scroller().scrollTop = 100;
larger.getBoundingClientRect = () => at(root.style.getPropertyValue("--ts") === "1.4" ? 260 : 300);
larger.click();
assert.equal(chosen().size, 1.4);
assert.equal(root.style.getPropertyValue("--ts"), "1.4");
assert.deepEqual(pressed(0), [word("size_larger")]);
assert.equal(scroller().scrollTop, 60, "the sheet wasn't scrolled to hold the button");

units(1)[1]!.click();
assert.equal(root.dataset["journal"], "plain");
units(2)[1]!.click();
assert.equal(root.dataset["motion"], "off");
assert.deepEqual(chosen(), { size: 1.4, journal: "plain", motion: "off" });
assert.deepEqual([1, 2].map(pressed), [[word("by_type")], [word("turn_off")]]);

pressMore(p.root);
openMore(p.root, "reading");
assert.deepEqual([0, 1, 2].map(pressed), [[word("size_larger")], [word("by_type")], [word("turn_off")]]);
delete root.dataset["motion"];
