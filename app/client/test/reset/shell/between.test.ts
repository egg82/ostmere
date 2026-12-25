// The answer that carries a scene nobody has read shows the town as it was before it. One told in the strip is told of at once, so the
// rest of the page stands as it is till the server has answered, and is drawn once.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { Reply } from "../../../src/reset/shell/server";
import { FakeEl, fakeDocument } from "../../fake-dom";
import { page, payload, pressed, set, upNote, wait, type Page } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("map/all").view;
const scene = payload<Wire["Shown"]>("scene_day").view.scene!;
const note = { ...payload<Wire["Shown"]>("talk/hard").view.notes[0]!, beside: { to: "card", id: base.cards[0]!.card } } as View["notes"][number];

Object.defineProperties(FakeEl.prototype, { clientHeight: { get: () => 30 }, scrollHeight: { get: () => 10 } });

const line = (id: string): Wire["Line"] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], line: id, text: `said ${id}` });
const tells = (id: string): View["scene"] => ({ ...scene, scene_id: id, lines: [line(id)], picture: base.picture, moved: [], more: false });
const view = (more: Partial<View> = {}): View => ({ ...base, home: [], ended: [], talk: [], scene: null, top_line: null, notes: [note], ...more });
const all = view(), less = (id: string): View => view({ scene: tells(id), cards: base.cards.slice(0, 1), notes: [] });
const shown = (v: View): Wire["Shown"] => ({ kind: "view", view: v });

let clock = 0;
/** The page with `all` up. What each action is answered is the test's to say. */
async function up(): Promise<{ p: Page; asked: string[]; answer(got: Reply | Error): Promise<void> }> {
  const asked: string[] = [], open: { yes(got: Reply): void; no(e: Error): void }[] = [];
  const p = await page(["map/all"], (s) => {
    Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }) });
    s.open = () => Promise.resolve(shown(all));
    s.act = ({ action }) => { asked.push(action.kind === "scene_shown" ? action.scene_id : action.kind); return new Promise((yes, no) => { open.push({ yes, no }); }); };
  }, () => (clock += 10_000));
  set(p, `[data-card="${base.cards[0]!.card}"]`);
  set(p, ".game > .panel", 0, 0, 900, 700);
  await pressed();
  return { p, asked, answer: async (got) => { const one = open.shift()!; if (got instanceof Error) one.no(got); else one.yes(got); await wait(20); } };
}
const cards = (p: Page): number => p.root.querySelectorAll(".work-card").length;
const said = (p: Page): string[] => p.root.querySelector(".strip > .lines")!.querySelectorAll(".said").map((n) => n.dataset["line"]!);

// it stands till the answer, whatever else asks for a draw, and then it is the answer's
let { p, asked, answer } = await up();
const n = cards(p);
assert.ok(n > 1 && upNote() === note.line, "control: the cards and the note are up");
p.held.take(shown(less("s1")));
await wait(20);
assert.deepEqual([said(p), asked], [["s1"], ["s1"]]);
assert.deepEqual([cards(p), upNote()], [n, note.line]);
p.held.take(shown(less("s1")));
assert.deepEqual([cards(p), upNote()], [n, note.line]);
await answer(shown(view({ cards: base.cards.slice(0, 2) })));
assert.deepEqual([cards(p), upNote()], [2, note.line]);

// one scene after another, each told in the strip
({ p, asked, answer } = await up());
p.held.take(shown(less("s1")));
await wait(20);
await answer(shown(less("s2")));
assert.deepEqual([said(p), asked, cards(p)], [["s1", "s2"], ["s1", "s2"], n]);
await answer(shown(all));
assert.equal(cards(p), n);

// refused, or no answer: it is drawn, and the server is told with the next view and not before
for (const got of [{ kind: "refused", why: "short", blocked: null, cannot_go: [], view: null } as Reply, new Error("lost")]) {
  ({ p, asked, answer } = await up());
  p.held.take(shown(less("s1")));
  await wait(20);
  assert.equal(cards(p), n);
  await answer(got);
  assert.deepEqual([cards(p), upNote(), asked], [1, null, ["s1"]]);
  p.held.take(shown(less("s1")));
  await wait(20);
  assert.deepEqual([cards(p), asked], [1, ["s1", "s1"]]);
  await answer(shown(all));
  assert.equal(cards(p), n);
}

// the strip can't tell of it yet: the page hidden, or the Map up
({ p, asked, answer } = await up());
Object.assign(fakeDocument, { visibilityState: "hidden" });
p.held.take(shown(less("s1")));
await wait(20);
assert.deepEqual([cards(p), asked], [1, []]);
Object.assign(fakeDocument, { visibilityState: "visible" });

({ p, asked, answer } = await up());
const mapNew = (): string => p.root.querySelector('.tab[data-tab="map"] .tab-new')!.textContent;
p.root.querySelector('.tab[data-tab="map"]')!.click();
await wait(20);
const was = mapNew();
p.held.take(shown({ ...less("s1"), map: base.map.map((s) => ({ ...s, new: was === "" })) }));
await wait(20);
assert.deepEqual(asked, []);
assert.notEqual(mapNew(), was);
