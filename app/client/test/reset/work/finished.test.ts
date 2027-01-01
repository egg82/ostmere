// A finished card is a plain tile with one line for how it went. Its words are in the strip, all of them, and are reported from there;
// what the strip can't hold with the newer ones has a scene, so none is lost and none is said twice.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import { endKey, playOf } from "../../../src/reset/scene/play";
import { going } from "../../../src/reset/work/facts";
import { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Ended = Wire["Ended"];
const base = payload<Wire["Shown"]>("talk/hard").view;
const card = base.cards.find((c) => c.group !== null && !going(base, c))!.card;
const line = (id: string): Wire["Line"] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const end = (of: string, at: number, ids: string[], more: Partial<Ended> = {}): Ended =>
  ({ card: of, name: `the ${of}`, result: null, lines: ids.map(line), hurts: [], brought: [], replaced: false, at, unheard: true, left_undone: false, ...more });
const view = (ended: Ended[]): View => ({ ...base, opened: null, scene: null, home: [], talk: [], top_line: null, ended });
const hurt = { person: "p", name: "Nan", bed_until: base.at + 7200, work_until: base.at + 9000 };
const went = { result: { id: "o", name: "It held" }, hurts: [hurt] };

const up = (v: View, shape: string | null = UPRIGHT): Promise<Page> => page(["talk/hard"], (s) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === shape, addEventListener: () => undefined }) });
  s.open = async () => ({ kind: "view", view: v });
});
const take = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v }); await wait(20); };
const tile = (p: Page): string => p.root.querySelectorAll(`.card-tap`).find((n) => n.dataset["card"] === card)!.querySelector(".card-result")!.textContent;
const strip = (p: Page): string[] => p.root.querySelectorAll(".strip .said").map((n) => n.dataset["line"]!);
const gone = (p: Page): string[] => p.root.querySelectorAll(".gone-card").map((n) => n.textContent);
const like = (text: string | undefined, wanted: RegExp): void => assert.ok(wanted.test(text ?? ""), `${text} isn't ${wanted}`);

// how it went and who is hurt, in place of what it brings and asks for; the words in the strip alone, each once
for (const shape of [UPRIGHT, RAIL]) {
  const p = await up(view([end(card, 5, ["a", "b"], went), end("gone", 6, ["c"], went)]), shape);
  like(tile(p), /^It held Nan Hurt.*2 hours/);
  like(gone(p)[0], /^the gone ?It held Nan Hurt/);
  const top = p.root.querySelectorAll(".card-tap").find((n) => n.dataset["card"] === card)!;
  assert.ok(top.querySelector(".card-upside")!.hidden && top.querySelector(".card-needs")!.hidden);
  assert.equal(p.root.querySelectorAll(".work-page .said").length, 0, "lines on a card");
  assert.deepEqual(strip(p), ["a", "b", "c"]);
  // heard, and then no longer sent: a card stands as it was until the page is next opened, and a line its own time (gonelines.test.ts)
  await take(p, view([end(card, 5, ["a", "b"], { ...went, unheard: false })]));
  await take(p, view([]));
  like(tile(p), /^It held/);
  assert.equal(gone(p).length, 1);
  assert.deepEqual(strip(p), ["a", "b", "c"], "said twice, or gone");
}

// one that left with parts undone has no row, though what its stage said is told
{
  const q = await up(view([end("gone", 6, ["c"], { ...went, left_undone: true })]));
  assert.deepEqual(gone(q), []);
  assert.deepEqual(strip(q), ["c"]);
}

// a later job's words don't hide those still owed
assert.deepEqual(strip(await up(view([end("x", 5, ["a"], { replaced: true }), end("y", 6, ["b"])]))), ["a", "b"]);

// where there is no strip, they have a scene
const p = await up(view([end(card, 5, ["a"])]), null);
assert.ok(p.root.querySelector(".scene-screen"), "nothing says them");

// the oldest have a scene until the rest fit together
const all = [end("x", 1, ["a"]), end("y", 2, ["b", "c"]), end("z", 3, ["d"])], past = new Set<string>();
const holds = (n: number) => (ends: readonly Ended[]): boolean => ends.flatMap((e) => e.lines).length <= n;
const told: string[] = [];
for (let play = playOf(view(all), past, holds(1)); play; play = playOf(view(all), past, holds(1))) { told.push(...play.heard); past.add(play.key); }
assert.deepEqual(told, ["a", "b", "c"]);
assert.ok(!past.has(endKey(all[2]!)), "what fits is the strip's");
assert.equal(playOf(view(all), new Set(), holds(4)), null);
// each fits alone, and not all together
const three = view([end("x", 1, ["a"]), end("y", 2, ["b"]), end("z", 3, ["c"])]), first = playOf(three, new Set(), holds(2))!;
assert.deepEqual(first.heard, ["a"]);
assert.equal(playOf(three, new Set([first.key]), holds(2)), null);

// a job's words had a scene of their own, and then a scene comes that is one line: the job's last line goes under it, not over it,
// where there is room for one alone. Else the scene is told to the server and never read.
{
  const scene = payload<Wire["Shown"]>("scene_day").view.scene!;
  Object.defineProperty(FakeEl.prototype, "clientHeight", { configurable: true, get: () => 20 });
  Object.defineProperty(FakeEl.prototype, "scrollHeight", { configurable: true, get(this: FakeEl) { return 20 * Math.max(1, this.querySelectorAll(".said").length); } });
  const q = await up({ ...view([end("gone", 5, ["a", "b"], { replaced: true })]), scene: { ...scene, scene_id: "s", lines: [line("c")], picture: null, moved: [] } } as View);
  for (let i = 0; i < 3 && q.root.querySelector(".scene-screen"); i++) { q.root.querySelector(".scene-screen .main-button")!.click(); await wait(20); }
  assert.equal(q.root.querySelector(".scene-screen"), null);
  assert.deepEqual(strip(q), ["c"], "the scene's line was pushed out");
  Object.defineProperty(FakeEl.prototype, "clientHeight", { configurable: true, get: () => 80 });
  const roomy = await up({ ...view([end("gone", 5, ["a", "b"])]), scene: { ...scene, scene_id: "s", lines: [line("c")], picture: null, moved: [] } } as View, RAIL);
  assert.deepEqual(strip(roomy), ["a", "b", "c"], "the job ended before the scene came");
}
