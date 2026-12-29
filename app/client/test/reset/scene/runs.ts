// A run of scenes made up for a test, and what is pressed in it.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { Reply } from "../../../src/reset/shell/server";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Scene = Wire["Scene"];
const base = payload<Wire["Shown"]>("quiet").view;
export const taps = payload<Wire["Shown"]>("scene_taps").view.scene!;
export const homely = payload<Wire["Shown"]>("home/hard").view, ending = payload<Wire["Shown"]>("close_end").view.end!;
const word = (id: string): string => base.own_words.find((w) => w.word === id)!.text;
export const NEXT = word("next"), LAST = word("scene_close"), AGAIN = word("try_again");
export const thing = taps.lines.find((l) => l.tap)!.tap!, gift = taps.moved[0]!;
assert.ok(gift.units !== 0, "control: something moved");

export const line = (id: string, more: Partial<Wire["Line"]> = {}): Wire["Line"] =>
  ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}`, ...more });
export const scene = (id: string, lines: (string | Wire["Line"])[], more: Partial<Scene> = {}): Scene =>
  ({ ...taps, scene_id: id, lines: lines.map((l) => (typeof l === "string" ? line(l) : l)), moved: [], ...more });
export const view = (more: Partial<View> = {}): View => ({ ...base, home: [], ended: [], talk: [], scene: null, top_line: null, end: null, ...more });

export interface Run { p: Page; asked: string[]; answer(got?: Error): Promise<void>; own: { now: boolean } }
/** The page on these, one after another as the server sends them. With `own.now` off each answer is the test's to give. */
export async function run(scenes: Scene[], more: Partial<View> = {}, after: Partial<View> = {}, now = true, wide: string | null = null): Promise<Run> {
  const asked: string[] = [], open: ((got?: Error) => void)[] = [], own = { now };
  let at = 0;
  const shown = (): Reply => ({ kind: "view", view: view({ ...(at === 0 ? more : {}), scene: scenes[at] ? { ...scenes[at]!, more: at < scenes.length - 1 } : null, ...(at === scenes.length ? after : {}) }) });
  const p = await page(["quiet"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === wide, addEventListener: () => undefined }) });
    s.open = () => Promise.resolve(shown());
    s.act = ({ action }) => {
      assert.ok(action.kind === "scene_shown");
      asked.push(action.scene_id);
      const reply = (): Reply => { at = scenes.findIndex((x) => x.scene_id === action.scene_id) + 1; return shown(); };
      return own.now ? Promise.resolve(reply()) : new Promise((yes, no) => { open.push((got) => { if (got) no(got); else yes(reply()); }); });
    };
  });
  return { p, asked, own, answer: async (got) => { open.shift()!(got); await wait(5); } };
}
export const ids = (p: Page): string[] => p.lines().map((l) => l.dataset["line"]!);
export const up = (p: Page): boolean => p.root.querySelector(".scene-screen") !== null;
export const ground = async (p: Page): Promise<void> => { p.root.querySelector(".saying")!.click(); await wait(5); };
export const button = async (p: Page): Promise<string> => { const said = p.main().textContent; p.main().click(); await wait(5); return said; };
export const parts = (p: Page): string[][] => p.root.querySelectorAll(".scene-part").map((n) => n.querySelectorAll(".said").map((l) => l.dataset["line"]!));


/** Two of two lines, the first of which moved something. */
export const two = [scene("s", ["s1", "s2"], { moved: [gift] }), scene("t", ["t1", "t2"], { picture: { ...taps.picture!, light: "night" } })];
