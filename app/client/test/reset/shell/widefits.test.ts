// Faults seen on pictures of the page at 1024 px and wider. The fake DOM lays nothing out, so what only a layout shows is held to its
// rule in the stylesheet, and the widths and heights are measured in a browser.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

let wide = true;
const turns: (() => void)[] = [];
/** The box of the picture: 600 px wide, 200 px high. */
Object.defineProperties(FakeEl.prototype, {
  clientWidth: { get: () => 600 },
  clientHeight: { get: () => 200 },
  getBoundingClientRect: { value(this: FakeEl) {
    return { height: this.className.includes("goal-bar") ? 100 : this.className.includes("head-tiles") ? 10 : 0, top: 0, bottom: 0, left: 0, width: 0 };
  } },
});
const observers: (() => void)[] = [];
Object.assign(globalThis, { ResizeObserver: class { constructor(private readonly run: () => void) { observers.push(run); } observe(): void { /* run by hand */ } disconnect(): void { /* nothing */ } } });

const styles = new Map<string, string>();

const up = (): Promise<Page> => page(["map/all"], () => {
  Object.assign(document, { documentElement: { style: { setProperty: (name: string, to: string) => { styles.set(name, to); } } } });
  Object.assign(window, { matchMedia: () => ({ get matches() { return wide; }, addEventListener: (_: string, f: () => void) => { turns.push(f); } }), scrollTo: () => undefined, scrollBy: () => undefined });
});
const p = await up();
const panel = p.root.querySelector(".panel")!;
const row = (): FakeEl => p.root.querySelector(".panel-lead")!;
const edit = (): void => { p.root.querySelector(".tq-side")!.click(); };
const tab = async (id: string): Promise<void> => { p.root.querySelector(`.tab[data-tab="${id}"]`)!.click(); await wait(20); };

// the mix's row is first in the panel, over the countdown, and only on the work tab
await tab("work");
assert.ok(row().querySelector(".to-day"), "the row is there to be placed");
assert.equal(panel.children[0], row());
await tab("book");
assert.equal(row().hidden, true);
await tab("work");
assert.deepEqual([panel.children[0], row().hidden], [row(), false]);

// it goes while the editor is open, and the keyboard is back on it after
edit();
await wait(20);
assert.ok(p.root.querySelector(".mix-page"));
assert.equal(row().hidden, true);
p.root.querySelector(".mix-page")!.querySelectorAll("button")[0]!.click();
await wait(20);
assert.equal(p.root.querySelector(".mix-page"), null);
assert.equal(row().hidden, false);
assert.equal(fakeDocument.activeElement, p.root.querySelector(".th-mix"));

// the tabs stand beside the editor, so each of them leaves it, its own tab too
for (const to of ["work", "book"]) {
  edit();
  await wait(20);
  assert.ok(p.root.querySelector(".mix-page"));
  await tab(to);
  assert.equal(p.root.querySelector(".mix-page"), null, `${to} does nothing`);
  assert.equal(fakeDocument.activeElement, p.root.querySelector(`.tab[data-tab="${to}"]`));
  await tab("work");
}

// the goal is over the picture, so the editor's height doesn't lose it
const headHeight = (): string | undefined => styles.get("--head-h");
for (const run of observers) run();
assert.equal(headHeight(), "10px");

// in one column it is the first thing on the work page again
wide = false;
for (const turn of turns) turn();
await wait(20);
const first = p.root.querySelector(".work-page")!.children[0]!;
assert.ok(first.classList.contains("th-head") && first.querySelector(".to-day"));
assert.ok(first.nextElementSibling!.classList.contains("tq-queue-list"), "Next stands under the mix");
for (const run of observers) run();
assert.equal(headHeight(), "110px");

// a town that shows whole has a box no wider than its drawing
wide = true;
for (const turn of turns) turn();
await wait(20);
const { view } = payload<Wire["Shown"]>("map/all");
p.held.take({ kind: "view", view: { ...view, scene: null, picture: { ...view.picture!, width: 768, height: 448 } } } as Wire["Shown"]);
await wait(20);
const size = (part: string, of: "width" | "maxWidth"): string => p.root.querySelector(`.scene-box ${part}`)!.style[of]!;
assert.ok(parseFloat(size(".looking-art", "width")) < 600, "this box is too low for the drawing at its full width");
assert.equal(size(".looking-box", "maxWidth"), size(".looking-art", "width"));

const css = readFileSync("src/reset/css/frame.css", "utf8");
assert.ok(/^ {2}\.goal-text \{ white-space: normal; \}$/m.test(css), "the goal wraps");
const head = readFileSync("src/reset/css/head.css", "utf8");
assert.ok(/^\.store-top \{[^}]*grid-template-columns: minmax\(0, 1fr\)/m.test(head)
  && /^\.store-top > \.store-name \{[^}]*overflow-wrap: anywhere;/m.test(head), "a store's row is no wider than its column");
assert.ok(/^ {2}\.strip > \.lines \{[^}]*overflow: hidden auto;/m.test(css), "a line taller than the strip can be read to its end");
// a line beside its face has one indent for all its rows: the face stands in it, and takes no room of the rows' own
assert.ok(/^ {2}\.strip \.person \{ --in: calc\(2\.25rem \/ var\(--ts, 1\) \+ \.5rem\); padding-left: var\(--in\); \}$/m.test(css), "a third row runs back under the face");
assert.ok(/^ {2}\.strip \.person > \.who > \.face \{ margin-left: calc\(-1 \* var\(--in\)\); \}$/m.test(css), "the face stands in the indent");
const book = readFileSync("src/reset/css/book.css", "utf8");
assert.ok(/^ {2}\.bf \{ display: grid;[^}]*height: calc\(100dvh - [^}]*\}$/m.test(book), "the Book ends where the panel does");
assert.equal(p.root.querySelector('.head-tile[data-card="stores"]')!.hidden, true, "the stores are named once");
assert.ok(/^ {2}\.left \{[^}]*overflow: hidden auto;/m.test(css), "the strip can be reached under three needs and a camp level");
assert.ok(css.includes(".stage > .scene-head:has(> .camp-bar:not([hidden])) { display: block; }"), "the camp's level stands with no need felt too");
assert.ok(/^ {2}\.scene-head > \.felt > \.chip::before \{ content: none; \}/m.test(css), "a need has its shape once");
assert.ok(/^ {2}\.panel > \.question-screen:not\(\.wide\) \{ display: flex; \}$/m.test(css), "a question is one column in the panel");
assert.ok(/^ {2}\.panel > \.question-screen:not\(\.wide\) > \.question-text \{ position: static; max-height: none; \}$/m.test(css), "its text isn't a box of its own");
assert.ok(/^ {2}\.panel > :is\(\.question-screen, \.waiting-screen\) > \.foot-bar \{ bottom: -1\.6rem; \}$/m.test(css), "nothing shows under its bar");

// the stores are in front of the player on their tab: New while it is up, told to the server once, and then no more
const marks = (): number => p.root.querySelectorAll(".tab-page .news").length;
await tab("stores");
const some = view.stores.filter((s) => !s.at_place).slice(0, 2);
assert.equal(some.length, 2, "the fixture has two stores in town");
const twoNew = { ...view, scene: null, stores: some.map((s) => ({ ...s, new: true })) };
p.held.take({ kind: "view", view: twoNew } as Wire["Shown"]);
await wait(20);
assert.equal(marks(), 2);
p.held.take({ kind: "view", view: structuredClone(twoNew) } as Wire["Shown"]);
await wait(20);
assert.equal(marks(), 2, "they stay while the player reads");
for (const s of some) assert.equal(p.server.looked.filter((id) => id === s.store).length, 1);
await tab("book");
await tab("stores");
assert.equal(marks(), 0);
