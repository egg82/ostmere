// What a finished card says is read: more than the room over the cards holds is told as a scene first, and the room stays three rows.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, watching, type Page } from "../page";

type View = Wire["View"];
type Line = Wire["Line"];
const base = payload<Wire["Shown"]>("first_day").view;
const scene = payload<Wire["Shown"]>("scene_day").view.scene!;

// Nothing lays out here: the room holds three rows, a line takes one, and a line that says "wide" takes four.
Object.defineProperties(FakeEl.prototype, {
  clientHeight: { get: () => 30 },
  scrollHeight: { get(this: FakeEl) { return this.querySelectorAll(".said").reduce((n, s) => n + (s.textContent.includes("wide") ? 40 : 10), 0); } },
});

const line = (id: string): Line => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const end = (at: number, ids: string[], more: Partial<Wire["Ended"]> = {}): Wire["Ended"] =>
  ({ card: "c1", name: "the job", result: null, lines: ids.map(line), hurts: [], brought: [], left_undone: false, replaced: false, at, unheard: true, ...more });
const view = (more: Partial<View>): View => ({ ...base, home: [], opened: { open_parts: [], open_skills: [] }, scene: null, ended: [], top_line: null, ...more });

const told: string[][] = [];
async function up(v: View): Promise<Page> {
  told.length = 0;
  watching.length = 0;
  return page(["first_day"], (s) => {
    const { open } = s;
    s.open = async () => changed(await open.call(s), () => v);
    s.look = (r) => { if (r.talk_ids.length > 0) told.push([...r.talk_ids]); return Promise.resolve(); };
  });
}
const playing = (p: Page): boolean => p.root.querySelector(".scene-screen") !== null;
const said = (p: Page): string[] => p.lines().map((n) => n.querySelector(".words")!.textContent);
const room = (p: Page): string[] => p.root.querySelector(".strip")!.querySelectorAll(".said").map((n) => n.querySelector(".words")!.textContent);
/** The room comes into view. */
const see = async (): Promise<void> => {
  for (const w of watching) for (const n of [...w.on]) if (n.className === "strip" && n.isConnected) w.sees(n);
  await wait(20);
};
const press = async (p: Page): Promise<void> => { p.main().click(); await wait(80); };

// two lines: a screen of its own, one line at a press; then the last line stands in the room, and only then is it reported
let p = await up(view({ ended: [end(5, ["a", "b"])] }));
assert.ok(playing(p));
assert.deepEqual(said(p), ["said a"]);
await press(p);
assert.deepEqual(said(p), ["said a", "said b"]);
assert.deepEqual(told, [], "reported before the player has gone on: a reload would not tell it again");
await press(p);
assert.ok(!playing(p), "told again when the same view came");
assert.deepEqual(room(p), ["said b"]);
await see();
assert.deepEqual(told, [["a", "b"]]);

// one short line: straight into the room
p = await up(view({ ended: [end(5, ["a"])] }));
assert.ok(!playing(p));
assert.deepEqual(room(p), ["said a"]);
assert.deepEqual(told, [], "reported for being in the page");
await see();
assert.deepEqual(told, [["a"]]);

// one line the room doesn't hold is told first
p = await up(view({ ended: [end(5, ["wide"])] }));
assert.ok(playing(p));
assert.deepEqual(told, []);
await press(p);
assert.deepEqual(room(p), ["said wide"]);
await see();
assert.deepEqual(told, [["wide"]]);

// what was shown before is not told as a scene
p = await up(view({ ended: [end(5, ["a", "b"], { unheard: false })] }));
assert.ok(!playing(p));
assert.deepEqual(room(p), ["said b"]);
assert.deepEqual(told, []);
// after the opening one column has no strip to say it in, unless it is a phone's (work/finished.test.ts)
p = await up(view({ opened: null, ended: [end(5, ["a", "b"])] }));
assert.ok(playing(p));

// a job that ended before a scene is told before it; those of a scene still unread are kept back by the server
p = await up(view({ ended: [end(5, ["a", "b"])], scene }));
assert.deepEqual(said(p), ["said a"]);
await press(p);
await press(p);
assert.ok(playing(p));
assert.deepEqual(p.lines().map((n) => n.dataset["line"]), ["a", "b", scene.lines[0]!.line], "then the scene");

// short lines stand together while they all fit, the oldest going first
p = await up(view({ ended: [end(1, ["a"]), end(2, ["b"]), end(3, ["c"]), end(4, ["d"])] }));
assert.deepEqual(room(p), ["said b", "said c", "said d"]);
await see();
assert.deepEqual(told, [["a", "b", "c", "d"]], "one pushed out before it was on screen has had its turn too");

// a short line and newer words, which come after it, are reported together: a longer job's, or a scene's
p = await up(view({ ended: [end(1, ["a"]), end(2, ["b", "c"])] }));
await press(p);
await press(p);
assert.deepEqual(room(p), ["said a", "said c"]);
await see();
assert.deepEqual(told, [["b", "c"], ["a"]]);
p = await up(view({ ended: [end(1, ["a"], { replaced: true })], top_line: line("s") }));
assert.deepEqual(room(p), ["said s"]);
await see();
assert.deepEqual(told, [["a"]]);

// a page nobody is looking at has shown nothing
Object.assign(fakeDocument, { visibilityState: "hidden" });
p = await up(view({ ended: [end(5, ["a"])] }));
await see();
assert.deepEqual(told, []);
Object.assign(fakeDocument, { visibilityState: "visible" });
