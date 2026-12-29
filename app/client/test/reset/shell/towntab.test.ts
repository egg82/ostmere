// Town's tab is there once its page has more on it than its title (SC3), and stays: from the first minute where the page is one column and
// has the picture, and on a wide page, whose middle has that, from the first person on.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { RAIL } from "../../../src/ui/layout";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
const first = payload<Wire["Shown"]>("first_day").view;
const alone: View = { ...first, home: [], ended: [], scene: null, people: [], screens: first.screens.map((s) => ({ ...s, new: true })) };
assert.ok(alone.opened && alone.picture && first.people.length > 0, "the fixture is the opening's, with a picture and people");

async function up(v: View, wide: boolean): Promise<Page> {
  return page(["first_day"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: wide && q === RAIL, addEventListener: () => undefined }), scrollTo: () => undefined });
    const { open } = s;
    s.open = async () => changed(await open.call(s), () => v);
  });
}
const there = (p: Page): boolean => !p.root.querySelector('.tab[data-tab="town"]')!.hidden;
const show = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v } as Wire["Shown"]); await wait(20); };

assert.equal(there(await up(alone, false)), true, "one column: the picture is there");
assert.equal(there(await up({ ...alone, opened: null }, true)), true, "after the opening it is there in any case");
const p = await up(alone, true);
assert.equal(there(p), false, "a wide page has the picture beside it");
await show(p, { ...alone, people: first.people.slice(0, 1) });
assert.equal(there(p), true);
await show(p, alone);
assert.equal(there(p), true, "once there it stays");

const opened: View = { ...alone, screens: first.screens.map((s) => ({ ...s, new: false })) };
assert.equal(there(await up(opened, true)), false, "opened before, on a phone, it still waits on a wide page for a person");
assert.equal(there(await up(opened, false)), true);

// the window goes from one column to wide and back: the tab goes and comes, and a wide page that had it open is on Tasks
const shape = { wide: false, turns: [] as (() => void)[] };
const turn = async (wide: boolean): Promise<void> => { shape.wide = wide; for (const f of shape.turns) f(); await wait(20); };
const q = await page(["first_day"], (s) => {
  Object.assign(window, { matchMedia: (m: string) => ({ get matches() { return shape.wide && m === RAIL; }, addEventListener: (_: string, f: () => void) => { if (m === RAIL) shape.turns.push(f); } }), scrollTo: () => undefined });
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => alone);
});
const current = (): string | undefined => q.root.querySelectorAll(".tab[data-tab]").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"];
q.root.querySelector('.tab[data-tab="town"]')!.click();
await wait(20);
assert.equal(current(), "town");
await turn(true);
assert.deepEqual([there(q), current()], [false, "work"]);
await turn(false);
assert.equal(there(q), true);

// its place in the rail is its own, so no other tab moves as it comes
const css = readFileSync("src/reset/css/frame.css", "utf8");
for (const [id, row] of [["stores", 2], ["town", 3], ["map", 5], ["book", 6]] as const) assert.ok(css.includes(`.rail .tab[data-tab="${id}"] { grid-row: ${row}; }`), id);

// each tab has its sign on a phone, which has none for the stores
const signs = readFileSync("src/css/shared/tab-signs.css", "utf8").split("\n");
const ids = p.root.querySelectorAll(".tab[data-tab]").map((t) => t.dataset["tab"]!).filter((id) => id !== "stores");
assert.equal(ids.length, 5);
for (const id of ids) assert.ok(signs.some((line) => line.includes(`[data-tab="${id}"]`) && line.includes("--icon: url(")), `${id} has no sign`);
