// A whole visit on a strip of three rows (ruling 612): a scene of two rows, a job's end, a raid, a reply and two lines of chatter. Every line is on
// screen once and in order, quick taps push out nothing unread, and the server hears of no line that wasn't seen.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import { FakeEl } from "../../fake-dom";
import { page, payload, pressed, set, wait, watching, type Page } from "../page";

type View = Wire["View"];
type Ended = Wire["Ended"];
const base = payload<Wire["Shown"]>("talk/hard").view, made = payload<Wire["Shown"]>("scene_day").view.scene!;

Object.defineProperties(FakeEl.prototype, {
  clientHeight: { get: () => 30 },
  scrollHeight: { get(this: FakeEl) { return this.querySelectorAll(".said").length * 10; } },
});
let skipped = 0;
const real = performance.now.bind(performance);
performance.now = () => real() + skipped;

const line = (id: string): Wire["Line"] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const end = (card: string | null, at: number, id: string): Ended =>
  ({ card, name: card, at, result: null, replaced: false, unheard: true, lines: [line(id)], hurts: [], brought: [], left_undone: false });
const talk = (id: string, reply: boolean): View["talk"][number] => ({ ...line(id), unheard: true, reply });
const scene = { ...made, scene_id: "s", lines: [line("s1"), line("s2")], picture: base.picture, moved: [] };
const job = end("c", 5, "job"), raid = end(null, 7, "raid");
const TALK = [talk("reply", true), talk("chat1", false), talk("chat2", false)];

for (const [name, shape, sceneFirst] of [["a phone, the scene last", UPRIGHT, false], ["a phone, the scene first", UPRIGHT, true], ["a wide page", RAIL, true], ["one column", null, true]] as const) {
  const heard = new Set<string>(), seen: string[] = [];
  let read = false;
  const answer = (): View => {
    const ended = sceneFirst && !read ? [] : [job, raid].map((e) => ({ ...e, unheard: !e.lines.every((l) => heard.has(l.line)), replaced: read && !sceneFirst }));
    return { ...base, opened: null, home: [], notes: [], questions: [], ended, top_line: read && !sceneFirst ? line("s2") : null,
      scene: read ? null : { ...scene, at: sceneFirst ? 3 : 9, more: sceneFirst }, talk: read ? TALK.map((l) => ({ ...l, unheard: !heard.has(l.line) })) : [] };
  };
  const see = (): void => {
    const up = p.root.querySelector(".scene-screen") ?? p.root.querySelector(shape === null ? ".talk-end" : ".strip");
    for (const n of up?.querySelectorAll(".said") ?? []) if (!seen.includes(n.dataset["line"]!)) seen.push(n.dataset["line"]!);
    for (const w of [...watching]) for (const n of [...w.on]) if (n.isConnected) w.sees(n);
  };
  watching.length = 0;
  const p: Page = await page(["talk/hard"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === shape, addEventListener: () => undefined }) });
    s.open = async () => ({ kind: "view", view: answer() });
    s.look = async ({ talk_ids }) => { for (const id of talk_ids) { assert.ok(seen.includes(id), `${name}: ${id} was told of unseen`); heard.add(id); } };
    s.act = async () => { read = true; return { kind: "view", view: answer() }; };
  });
  const strip = (): string[] => p.root.querySelectorAll(".strip .said").map((n) => n.dataset["line"]!);
  const poll = async (): Promise<void> => { if (p.root.querySelector(".strip")) set(p, ".strip", 0, 0, 360, 80); see(); await wait(20); p.held.take({ kind: "view", view: answer() }); await wait(40); see(); await wait(20); };
  for (let n = 0; ; n++) {
    await poll();
    const next = p.root.querySelector(".scene-screen .main-button");
    if (!next) break;
    assert.ok(n < 20, "it never ends");
    next.click();
  }
  await poll();
  if (shape !== null) {
    const before = strip();
    assert.equal(before.at(-1), "reply", name);
    for (let i = 0; i < 3; i++) { await pressed(); await poll(); }
    assert.deepEqual(strip(), before, `${name}: a quick tap changed what is said`);
    assert.ok(!heard.has("chat1"), name);
    for (let i = 0; i < 3; i++) { skipped += 4000; await pressed(); await poll(); }
  }
  const story = sceneFirst ? ["s1", "s2", "job", "raid"] : ["job", "raid", "s1", "s2"];
  assert.deepEqual(seen, [...story, "reply", "chat1", "chat2"], name);
  assert.deepEqual([...heard].sort(), ["chat1", "chat2", "job", "raid", "reply"], name);
}
