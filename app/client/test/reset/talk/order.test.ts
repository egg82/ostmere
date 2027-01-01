// What a visit tells is read in the order it happened, whether the strip or a screen tells it: each line once, and on screen before the
// server hears that it was.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import { skipClock } from "../../skip-clock";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Ended = Wire["Ended"];
type Scene = Wire["Scene"];
const base = payload<Wire["Shown"]>("talk/hard").view, made = payload<Wire["Shown"]>("scene_day").view.scene!;
const line = (id: string): Wire["Line"] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const end = (of: string, at: number, ids: string[]): Ended =>
  ({ card: of, name: `the ${of}`, result: null, lines: ids.map(line), hurts: [], brought: [], left_undone: false, replaced: false, at, unheard: true });
const scene = (id: string, at: number, ids: string[]): Scene => ({ ...made, scene_id: id, at, more: false, lines: ids.map(line), picture: null, moved: [] });

/** One thing after another, as the server tells them: up to the next scene, and what ended after it with the answer to that scene's end. */
function answers(news: readonly (Ended | Scene)[], heard: ReadonlySet<string>, read: ReadonlySet<string>, opened: View["opened"]): View {
  const stop = news.findIndex((n) => "scene_id" in n && !read.has(n.scene_id)), upto = stop < 0 ? news : news.slice(0, stop);
  const ended = upto.flatMap((n, i) => ("scene_id" in n ? [] : [{ ...n, unheard: n.lines.some((l) => !heard.has(l.line)), replaced: upto.slice(i).some((m) => "scene_id" in m) }]));
  const last = upto.at(-1);
  return { ...base, opened, home: [], talk: [], ended, scene: stop < 0 ? null : { ...news[stop] as Scene, more: stop < news.length - 1 }, top_line: last && "scene_id" in last ? last.lines.at(-1)! : null };
}

interface Read { lines: string[]; told: string[]; presses: number }

async function reads(shape: string | null, news: readonly (Ended | Scene)[], opened: View["opened"] = null): Promise<Read> {
  const heard = new Set<string>(), read = new Set<string>(), out: Read = { lines: [], told: [], presses: 0 };
  let p: Page | null = null;
  const see = (): void => {
    const up = p?.root.querySelector(".scene-screen");
    for (const n of (up ?? p?.root.querySelector(".strip"))?.querySelectorAll(".said") ?? []) if (!out.lines.includes(n.dataset["line"]!)) out.lines.push(n.dataset["line"]!);
  };
  const tell = (ids: readonly string[]): void => {
    see();
    for (const id of ids) { assert.ok(!p || out.lines.includes(id), `${id} was told of unread`); if (!heard.has(id)) out.told.push(id); heard.add(id); }
  };
  p = await page(["talk/hard"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === shape, addEventListener: () => undefined }) });
    s.open = async () => ({ kind: "view", view: answers(news, heard, read, opened) });
    s.look = async (l) => { await wait(5); tell(l.talk_ids); };
    s.act = async ({ action }) => {
      assert.equal(action.kind, "scene_shown");
      const id = (action as { scene_id: string }).scene_id;
      tell((news.find((n) => "scene_id" in n && n.scene_id === id) as Scene).lines.map((l) => l.line));
      read.add(id);
      return { kind: "view", view: answers(news, heard, read, opened) };
    };
  });
  for (;;) {
    await wait(80);
    see();
    const next = p.root.querySelector(".scene-screen .main-button");
    if (!next) return out;
    assert.ok(out.presses++ < 40, "it never ends");
    next.click();
  }
}

const LONG = ["s1", "s2", "s3"];
const stop = skipClock();
for (const [name, shape] of [["a phone", UPRIGHT], ["a wide page", RAIL], ["one column", null]] as const) {
  const order = async (news: readonly (Ended | Scene)[], what: string, opened: View["opened"] = null): Promise<Read> => {
    const got = await reads(shape, news, opened), all = news.flatMap((n) => n.lines.map((l) => l.line));
    assert.deepEqual(got.lines, all, `${what}, on ${name}`);
    const sure = all.filter((id) => got.told.includes(id));
    assert.deepEqual(got.told, sure, `the record of ${what}, on ${name}`);
    return got;
  };
  const alone = await order([scene("s", 5, LONG)], "a scene alone");
  assert.equal(alone.presses, 3);
  const at = await order([end("x", 5, ["a"]), scene("s", 5, LONG)], "a job and the scene it brings");
  const before = await order([end("x", 1, ["a"]), end("y", 2, ["b"]), scene("s", 5, LONG)], "two jobs before a scene");
  if (shape !== null) assert.deepEqual([at.presses, before.presses], [3, 4], "the job's words come with the scene's first line, and those from before it at one press");
  await order([end("x", 1, ["a"]), end("y", 5, ["b"]), scene("s", 5, LONG)], "a job before and one at the scene");
  await order([scene("s", 5, LONG), end("x", 7, ["a"])], "a job after a scene");
  await order([end("x", 5, ["a"]), scene("s", 5, LONG), end("y", 7, ["b"]), scene("t", 9, ["t1", "t2", "t3"]), end("z", 11, ["c"])], "a job between two scenes");
  await order([end("x", 5, ["a"]), scene("s", 5, ["s1"]), end("y", 7, ["b"]), scene("t", 7, ["t1", "t2", "t3"])], "a scene of one line, then a long one");
  await order([scene("s", 5, LONG), end("y", 7, ["b"]), scene("t", 9, ["t1"])], "a long scene, then one of one line");
  await order([end("x", 5, ["a"]), scene("s", 5, LONG), end("y", 7, ["b"]), scene("t", 9, ["t1"])], "the same in the opening", { ...(payload<Wire["Shown"]>("first_day").view.opened!) });
}
stop();
