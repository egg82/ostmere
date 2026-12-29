// The page at 1024 px and wider (SC5, SC77): short scenes are said in the strip, the others have the picture's column, and the panel is what scrolls.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { scrolled, scrollPage } from "../../../src/reset/frame/scroll";
import { fakeDocument, FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Line = Wire["Line"];
const base = payload<Wire["Shown"]>("map/all").view;
const scene = payload<Wire["Shown"]>("scene_day").view.scene!;
const { tap } = payload<Wire["Shown"]>("scene_45_lines").view.scene!.lines.find((l) => l.tap !== null)!;

// Nothing lays out here: the strip holds three rows, a line takes one, and a line that says "wide" takes two.
Object.defineProperties(FakeEl.prototype, {
  clientHeight: { get: () => 30 },
  scrollHeight: { get(this: FakeEl) { return this.querySelectorAll(".said").reduce((n, s) => n + (s.textContent.includes("wide") ? 20 : 10), 0); } },
});

const line = (id: string, more: Partial<Line> = {}): Line =>
  ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}`, ...more });
const tells = (id: string, lines: Line[], picture = base.picture): View["scene"] => ({ ...scene, scene_id: id, lines, picture, moved: [] });
const view = (more: Partial<View> = {}): View => ({ ...base, home: [], ended: [], talk: [], scene: null, top_line: null, ...more });
const show = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v } as Wire["Shown"]); await wait(20); };

let windowMoved = 0;
async function up(v: View): Promise<Page> {
  const p = await page(["map/all"], (s) => {
    Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => { windowMoved += 1; }, scrollBy: () => { windowMoved += 1; } });
    const { open } = s;
    s.open = async () => changed(await open.call(s), () => v);
    s.act = (a) => { asked.push(a); return Promise.resolve({ kind: "view", view: { ...v, scene: null } } as Wire["Shown"]); };
  });
  return p;
}
const asked: unknown[] = [];
const shown = (): string[] => JSON.stringify(asked).match(/"scene_id":"[^"]+"/g)?.map((s) => s.slice(12, -1)) ?? [];
const strip = (p: Page): string[] => p.root.querySelector(".strip > .lines")!.querySelectorAll(".said").map((n) => n.dataset["line"]!);
const playing = (p: Page): boolean => p.root.querySelector(".left > .scene-screen") !== null;
const tab = async (p: Page, id: string): Promise<void> => { p.root.querySelector(`.tab[data-tab="${id}"]`)!.click(); await wait(20); };

// a short scene is said in the strip, and the server is told once
let p = await up(view({ scene: tells("s1", [line("a"), line("b")]) }));
assert.ok(!playing(p));
assert.deepEqual(strip(p), ["a", "b"]);
assert.deepEqual(shown(), ["s1"]);
await show(p, view());
assert.deepEqual(shown(), ["s1"]);

// under the Map and the Book it waits: the server is told once the strip is there again
for (const over of ["map", "book"]) {
  await tab(p, over);
  asked.length = 0;
  await show(p, view({ scene: tells(`under-${over}`, [line(over)]) }));
  assert.ok(!playing(p));
  assert.deepEqual(shown(), [], `told under the ${over}`);
  await tab(p, "work");
  assert.deepEqual(shown(), [`under-${over}`]);
  assert.equal(strip(p).at(-1), over);
}

// Town and the mixes leave the strip up
await tab(p, "town");
asked.length = 0;
await show(p, view({ scene: tells("s2", [line("t")]) }));
assert.deepEqual(shown(), ["s2"]);

// what isn't short has the picture's column, with the rail and the panel there and out of reach
const elsewhere = { ...base.picture!, drawing: "another" };
const long: [string, View["scene"]][] = [
  ["three lines", tells("l1", [line("a"), line("b"), line("c")])],
  ["a thing to tap", tells("l2", [line("a", { tap })])],
  ["another place", tells("l3", [line("a")], elsewhere)],
  ["two lines that don't fit together", tells("l4", [line("wide1"), line("wide2")])],
];
for (const [what, s] of long) {
  asked.length = 0;
  p = await up(view({ scene: s }));
  assert.ok(playing(p), what);
  assert.deepEqual(strip(p), [], what);
  for (const part of [".rail", ".panel"]) assert.equal((p.root.querySelector(part) as FakeEl & { inert?: boolean }).inert, true, what);
  assert.ok(p.root.querySelector(".panel .home-screen"), `${what}: the page round it went`);
}

// a line goes whole: the oldest are taken out until the rest fit, and the newest is last
p = await up(view());
for (const id of ["a", "b", "c", "d"]) await show(p, view({ top_line: line(id) }));
assert.deepEqual(strip(p), ["b", "c", "d"]);
await show(p, view({ top_line: line("wide") }));
assert.deepEqual(strip(p), ["d", "wide"]);

// the panel scrolls, and never the window
const panel = p.root.querySelector(".panel")! as FakeEl & { scrollTop: number };
scrollPage(240);
assert.equal(panel.scrollTop, 240);
assert.equal(scrolled(), 240);
await tab(p, "town");
assert.equal(panel.scrollTop, 0, "another tab begins at its top");
assert.equal(windowMoved, 0);
assert.ok(fakeDocument.body.querySelector(".game"));

// the copy that is measured has a line as tall as its face, as the strip has: else a line of story is thought to fit that doesn't
assert.ok(/\.strip\.probe > \.said \{ display: flow-root; \}/.test(readFileSync("src/reset/css/frame.css", "utf8")));
