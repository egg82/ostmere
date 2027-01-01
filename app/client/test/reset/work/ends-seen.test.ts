// After the opening a finished card's words are reported once they have been on screen: one report for each job, and an unread one
// stays listed after a newer one.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { Last } from "../../../src/reset/work/last";
import { UPRIGHT } from "../../../src/ui/layout";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, wait, watching, type Page } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("talk/hard").view;
const card = base.cards.find((c) => c.group !== null)!.card;
const line = (id: string): Wire["Line"] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const end = (at: number, ids: string[], unheard = true): Wire["Ended"] => ({ card, name: "the job", result: null, lines: ids.map(line), hurts: [], brought: [], left_undone: false, replaced: false, at, unheard });
const view = (ended: Wire["Ended"][]): View => ({ ...base, opened: null, scene: null, home: [], talk: [], ended });

const told: string[][] = [];
let answer = (): Promise<void> => Promise.resolve();
const up = async (v: View): Promise<Page> => {
  told.length = 0;
  answer = () => Promise.resolve();
  watching.length = 0;
  return page(["talk/hard"], (s) => {
    Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });   // where the strip is
    s.open = async () => ({ kind: "view", view: v });
    s.look = (r) => { if (r.talk_ids.length > 0) told.push([...r.talk_ids]); return answer(); };
  });
};
/** The observers still on a line's node. */
const onWords = (): { sees(t: FakeEl): void; node: FakeEl }[] =>
  watching.flatMap((w) => [...w.on].filter((n) => n.className.includes("said") || n.className === "strip").map((node) => ({ sees: w.sees, node })));
const see = async (): Promise<void> => { for (const w of onWords()) w.sees(w.node); await wait(20); };
const again = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: { ...v } }); await wait(20); };
const visibility = (state: "hidden" | "visible"): void => {
  Object.assign(fakeDocument, { visibilityState: state });
  fakeDocument.fire({ type: "visibilitychange" } as never, false);
};

// drawn again and again before it is seen: one node is watched, the one in the page, and one report is sent
let v = view([end(5, ["a", "b"])]);
let p = await up(v);
await again(p, v);
await again(p, v);
assert.equal(onWords().length, 1, "an observer of a replaced node stayed behind");
assert.ok(onWords()[0]!.node.isConnected, "what is watched isn't in the page");
assert.deepEqual(told, []);
await see();
assert.deepEqual(told, [["a", "b"]]);
// the server's next view hasn't come: the same words drawn again are not told again
await again(p, v);
await see();
assert.deepEqual(told, [["a", "b"]], "told twice");
// an answer that still owes them is believed over what the tab has sent
await again(p, view([end(5, ["a", "b"])]));
await see();
assert.deepEqual(told, [["a", "b"], ["a", "b"]], "the server's next answer is not believed");
told.pop();
// the same lines at the end of a later job are
await again(p, view([end(9, ["a", "b"])]));
await see();
assert.deepEqual(told, [["a", "b"], ["a", "b"]]);

// one that didn't arrive is sent again when it is next on screen
p = await up(v);
answer = () => Promise.reject(new Error("no answer"));
await see();
answer = () => Promise.resolve();
await again(p, v);
await see();
await again(p, v);
await see();
assert.deepEqual(told, [["a", "b"], ["a", "b"]]);

// not while the tab is hidden, and once it is seen
p = await up(v);
visibility("hidden");
await see();
assert.deepEqual(told, []);
visibility("visible");
await wait(20);
await see();
assert.deepEqual(told, [["a", "b"]]);

// the opening's one line in the room is told once too
const opening = (vv: View): View => ({ ...vv, opened: { open_parts: [], open_skills: [] } });
v = opening(view([end(5, ["a"])]));
p = await up(v);
assert.deepEqual(told, [], "reported for being in the page");
await see();
await again(p, v);
await see();
assert.deepEqual(told, [["a"]]);

// an unread end stays listed after a newer one; a read one doesn't, and the opening lists as before
const listed = (first: Wire["Ended"], opened: View["opened"]): number[] => {
  const last = new Last();
  last.of({ ...view([first]), opened }, true);
  return last.of({ ...view([first, end(9, ["c"])]), opened }, true).ended.map((e) => e.at);
};
assert.deepEqual(listed(end(5, ["a"]), null), [5, 9]);
assert.deepEqual(listed(end(5, ["a"], false), null), [9]);
assert.deepEqual(listed(end(5, ["a"]), { open_parts: [], open_skills: [] }), [9]);
