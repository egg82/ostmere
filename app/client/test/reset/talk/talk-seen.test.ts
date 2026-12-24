// A line of talk is reported as shown only once it has been on screen: not with the tab hidden, nor under a scene.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("talk/hard").view;
const scene = payload<Wire["Shown"]>("scene_day").view.scene!;
const all = base.talk.map((l) => l.line);

const told: string[][] = [];
const visibility = (state: "hidden" | "visible"): void => {
  Object.assign(fakeDocument, { visibilityState: state });
  fakeDocument.fire({ type: "visibilitychange" } as never, false);
};
const again = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v }); await wait(80); };
const up = async (): Promise<Page> => {
  told.length = 0;
  return page(["talk/hard"], (s) => { s.look = (r) => { if (r.talk_ids.length > 0) told.push([...r.talk_ids]); return Promise.resolve(); }; });
};

// drawn in a hidden tab: told when the tab is seen, and once
Object.assign(fakeDocument, { visibilityState: "hidden" });
let p = await up();
assert.ok(p.root.querySelector(".talk-line"), "the talk isn't drawn");
assert.deepEqual(told, [], "reported from a hidden tab");
visibility("visible");
visibility("hidden");
visibility("visible");
assert.deepEqual(told, [all]);

// a scene that lies over the home screen as the tab is seen: nothing until it has been read
Object.assign(fakeDocument, { visibilityState: "hidden" });
p = await up();
await again(p, { ...base, scene });
assert.ok(p.root.querySelector(".scene-screen"), "the scene isn't up");
visibility("visible");
assert.deepEqual(told, [], "reported under a scene");

// a line that went and is told again is reported again
p = await up();
assert.deepEqual(told, [all]);
await again(p, { ...base, talk: [] });
await again(p, { ...base });
assert.deepEqual(told, [all, all]);
