// A line of talk is said in the strip (SC48, SC77, ruling 612): one at a press, two a visit, once the newest line has been read; a reply at once.
// The server hears of it once it has stood there in sight, and never of one that wasn't said.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEl, fakeDocument } from "../../fake-dom";
import { page, payload, pressed, set, upNote, wait, watching, type Page } from "../page";

type View = Wire["View"];
type Line = Wire["Line"];
type Ended = Wire["Ended"];
const base = payload<Wire["Shown"]>("talk/hard").view;
const scene = payload<Wire["Shown"]>("scene_day").view.scene!;

// Nothing lays out here: the strip holds three rows, a line takes one, and a line that says "wide" takes two.
Object.defineProperties(FakeEl.prototype, {
  clientHeight: { get: () => 30 },
  scrollHeight: { get(this: FakeEl) { return this.querySelectorAll(".said").reduce((n, s) => n + (s.textContent.includes("wide") ? 20 : 10), 0); } },
});

const line = (id: string): Line => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const talk = (...ids: string[]): View["talk"] => ids.map((id, i) => ({ ...base.talk[i % 3]!, line: id, text: `said ${id}`, reply: false, unheard: true }));
const replies = (...ids: string[]): View["talk"] => talk(...ids).map((l) => ({ ...l, reply: true }));
const end = (card: string, ...ids: string[]): Ended => ({ card, name: card, at: base.at - 5, result: null, replaced: false, unheard: true, lines: ids.map(line), hurts: [], left_undone: false });
const view = (more: Partial<View> = {}): View => ({ ...base, opened: null, home: [], ended: [], scene: null, top_line: null, notes: [], questions: [], talk: talk("t1", "t2"), ...more });

let skipped = 0;
const real = performance.now.bind(performance);
performance.now = () => real() + skipped;

let told: string[] = [];
let answer = (): Promise<void> => Promise.resolve();
async function up(v: View, shape: string | null = UPRIGHT): Promise<Page> {
  told = [];
  watching.length = 0;
  answer = () => Promise.resolve();
  const p = await page(["talk/hard"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === shape, addEventListener: () => undefined }) });
    s.open = async () => ({ kind: "view", view: v });
    s.look = (r) => { told.push(...r.talk_ids); return answer(); };
  });
  if (p.root.querySelector(".strip")) set(p, ".strip", 0, 0, 360, 80);
  return p;
}
const show = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v }); await wait(30); };
const strip = (p: Page): string[] => p.root.querySelectorAll(".strip .said").map((n) => n.dataset["line"]!);
/** What is watched comes into view. */
const see = async (): Promise<void> => { for (const w of [...watching]) for (const n of [...w.on]) w.sees(n); await wait(5); };
/** The strip has been on screen as it is for so long, and then the page is pressed. */
const press = async (p: Page, ms = 4000): Promise<void> => {
  await show(p, p.held.latest!.kind === "view" ? p.held.latest!.view : base);
  skipped += ms;
  await pressed();
};

// a line a press, with the speaker's face, and nowhere else; told once it has stood in sight, each once
let p = await up(view());
await wait(20);
assert.deepEqual(strip(p), [], "it came with no press");
await pressed();
assert.deepEqual(strip(p), [], "nothing of the strip had been on screen");
await press(p);
assert.deepEqual(strip(p), ["t1"]);
assert.ok(p.root.querySelector(".strip .said .face") && p.root.querySelector(".strip .said .name"), "no face and name");
assert.equal(p.root.querySelectorAll(".said").length, 1, "it is said elsewhere too");
assert.deepEqual(told, [], "told before it was seen");
await see();
assert.deepEqual(told, ["t1"]);
await press(p);
assert.deepEqual(strip(p), ["t1", "t2"]);
await see();
await press(p);
assert.deepEqual([strip(p), told], [["t1", "t2"], ["t1", "t2"]]);

// two a visit; a press before the newest line has been read brings none, and loses none
p = await up(view({ talk: talk("t1", "t2", "t3") }));
await press(p);
await press(p, 3500);
assert.deepEqual(strip(p), ["t1"], "it came too soon");
await press(p, 600);
assert.deepEqual(strip(p), ["t1", "t2"]);
await press(p);
assert.deepEqual(strip(p), ["t1", "t2"], "a third");

// what the server no longer owes was said before
p = await up(view({ talk: talk("t1").map((l) => ({ ...l, unheard: false })) }));
await press(p);
assert.deepEqual(strip(p), []);

// what didn't arrive is told again, also when newer lines have pushed it out
p = await up(view({ talk: talk("t1") }));
await press(p);
answer = () => Promise.reject(new Error("no answer"));
await see();
answer = () => Promise.resolve();
await show(p, view({ talk: talk("t1"), ended: [end("c", "a", "b", "c")] }));
assert.deepEqual([strip(p), told], [["a", "b", "c"], ["t1", "t1"]]);

// one pushed out before it was seen is said again when there is room, and not told
p = await up(view({ talk: talk("t1") }));
await press(p);
await show(p, view({ talk: talk("t1"), ended: [end("c", "a", "b", "c")] }));
assert.deepEqual([strip(p), told], [["a", "b", "c"], []]);
await press(p, 0);
assert.deepEqual([strip(p), told], [["a", "b", "c"], []], "talk pushed out a line nobody has read");
await press(p);
assert.deepEqual(strip(p), ["b", "c", "t1"]);

// talk may push out story that has been read: a finished card's words, a scene's in the strip, the last line of one that was read
const stories: [string, Partial<View>][] = [["a card's", { ended: [end("c", "a", "wide")] }], ["a scene's", { scene: { ...scene, scene_id: "s", lines: [line("a"), line("wide")], picture: base.picture, moved: [] } }]];
for (const [what, more] of stories) {
  p = await up(view(more));
  await show(p, view("scene" in more ? {} : more));
  await press(p, 0);
  assert.deepEqual(strip(p), ["a", "wide"], what);
  assert.ok(!told.includes("t1"), `${what}: told of what wasn't said`);
  await press(p);
  assert.deepEqual(strip(p), ["wide", "t1"], what);
}

// a reply comes at once, with no press, and is none of the two
p = await up(view({ talk: talk("t1", "t2") }));
await press(p);
await see();
await show(p, view({ talk: [{ ...talk("t1")[0]!, unheard: false }, ...talk("t2"), ...replies("r1", "r2")] }));
assert.deepEqual(strip(p), ["t1", "r1", "r2"]);
await see();
assert.deepEqual(told, ["t1", "r1", "r2"]);
await press(p);
assert.deepEqual(strip(p), ["r1", "r2", "t2"]);

// one that waits as the page opens stands with the news, and where both don't fit it waits until that has been read
p = await up(view({ talk: replies("r1"), ended: [end("c", "a", "b")] }));
assert.deepEqual(strip(p), ["a", "b", "r1"]);
p = await up(view({ talk: replies("r1"), ended: [end("c", "a", "wide")] }));
await press(p, 0);
assert.deepEqual([strip(p), told.includes("r1")], [["a", "wide"], false]);
await press(p);
assert.deepEqual(strip(p), ["wide", "r1"]);

// not beside an open question, nor with a sheet up, nor on a tab without the strip
p = await up(view({ questions: base.questions }));
p.root.querySelector(".question-row")!.click();
await press(p);
assert.deepEqual(strip(p), []);

// a note that waits for the strip goes first, and talk comes once it has gone
const card = base.cards.find((c) => c.group !== null)!.card;
p = await up(view({ notes: [{ line: "n", text: "A note.", beside: { to: "card", id: card }, links: [], leads: null }] }));
set(p, `[data-card="${card}"]`, 0, 80, 360, 660);
await press(p);
assert.deepEqual([upNote(), strip(p)], ["n", []]);
fakeDocument.body.querySelector(".note .cross")!.click();   // a press too
await wait(20);
assert.deepEqual([upNote(), strip(p)], [null, ["t1"]]);

// a tap on the strip does nothing, on a face either (SC77)
p = await up(view({ screens: base.screens }));
await press(p);
p.root.querySelector(".strip .said .face")!.click();
p.root.querySelector(".strip")!.click();
await wait(10);
assert.equal(p.root.querySelectorAll(".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"], "work");

// in one column that isn't a phone's there is no strip: plain lines under the cards, on Tasks alone, each told as it is seen
p = await up(view(), null);
const plain = (): string[] => p.root.querySelectorAll(".tab-page .talk-end .said").map((n) => n.dataset["line"]!);
assert.deepEqual(plain(), ["t1", "t2"]);
assert.equal(p.root.querySelector(".tab-page")!.children.at(-1)!.className, "talk-end");
assert.deepEqual(told, []);
const first = watching.flatMap((w) => [...w.on].filter((n) => n.dataset["line"] === "t1").map((n) => ({ w, n })))[0]!;
first.w.sees(first.n);
await wait(5);
assert.deepEqual(told, ["t1"]);
p.root.querySelector('[data-tab="town"]')!.click();
assert.deepEqual(plain(), []);
