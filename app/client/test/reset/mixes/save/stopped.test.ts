// A mix that has stopped: Edit glows, at the head and on its row of the list, and no longer once it runs again. The first time
// the page says what to do, a step at a time.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, type Page } from "../../page";
import { one, press, type } from "../editor/helpers";

const base = payload<Wire["Shown"]>("first_day").view;
const parts = [{ kind: "card" as const, card: base.cards[1]!.card, share: 10_000, name: base.cards[1]!.name, finished: false }];
const retired = { id: base.cards[1]!.card, name: base.cards[1]!.name, heir: { id: base.cards[2]!.card, name: base.cards[2]!.name } };
const day = { ...base.days[0]!, active: "m", running: null, job: null, rule_on: null };

const up = (mixes: Wire["View"]["mixes"], stop_lesson: string | null = null): Promise<Page> => page(["first_day"], (server) => {
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes, days: [day], stop_lesson } });
});
const glows = (p: Page): boolean[] => [".th-head .th-edit", ".th-head .tq-side"].map((at) => p.root.querySelector(at)!.classList.contains("glow"));

const main = { mix: "m", name: "Main", parts, retired: null };
assert.deepEqual(glows(await up([{ ...main, retired }])), [true, true]);
assert.deepEqual(glows(await up([main])), [false, false]);

// the first time, the steps: the strip's, then the editor's two, each gone as it is done
const two = [{ ...parts[0]!, share: 5_000 }, { ...parts[0]!, card: base.cards[2]!.card, name: base.cards[2]!.name, share: 5_000 }];
const gone = { id: parts[0]!.card, name: retired.name, heir: { id: two[1]!.card, name: retired.heir.name } };
const step = (p: Page, at: string): string => p.root.querySelectorAll(`${at} .stop-lesson`).filter((n) => !n.hidden).map((n) => n.textContent).join();
const first = (p: Page): string[] => [step(p, ".strip"), step(p, ".mix-page")];
const inEditor = async (mix: typeof parts, lesson = true): Promise<Page> => {
  const p = await up([{ ...main, parts: mix, retired: gone }], lesson ? "m" : null);
  assert.equal(step(p, ".strip"), lesson ? `${gone.name} is over, and ${retired.heir.name} takes its place. Your mix Main has stopped. Open Edit.` : "");
  press(one(p, ".th-head .th-edit"));
  return p;
};
let p = await inEditor(parts);
assert.deepEqual(first(p), ["", `Add ${retired.heir.name}, and take ${gone.name} out.`]);
p = await inEditor(two);
assert.deepEqual(first(p), ["", `Add ${retired.heir.name}, and take ${gone.name} out.`]);
type(p, 0, "0");
assert.deepEqual(first(p), ["", "Save, and the mix runs again."]);
p = await inEditor(two, false);
assert.deepEqual(first(p), ["", ""]);
