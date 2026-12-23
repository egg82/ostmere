// A scene over the work page isn't leaving it: in the opening what was new still stands there when the scene has been read (ruling 541).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, wait } from "../page";

const base = payload<Wire["Shown"]>("first_day").view, { scene } = payload<Wire["Shown"]>("home/hard").view;
assert.ok(scene, "control: there is a scene to play");
const kept = async (opened: boolean): Promise<boolean> => {
  const p = await page(["first_day"]), view = { ...base, scene: null, opened: opened ? base.opened : null };
  p.held.take({ kind: "view", view });
  const work = p.root.querySelector(".work-page");
  assert.ok(work, "control: the work page is up");
  p.held.take({ kind: "view", view: { ...view, scene } });
  assert.ok(p.root.querySelector(".scene-screen"), "control: the scene is up");
  p.server.act = () => Promise.resolve({ kind: "view", view });
  for (let i = 0; i < 20 && p.root.querySelector(".scene-screen"); i++) { p.main().click(); await wait(5); }
  assert.equal(p.root.querySelector(".scene-screen"), null, "the scene never ended");
  return p.root.querySelector(".work-page") === work;
};
assert.equal(await kept(true), true);
assert.equal(await kept(false), false, "after the opening a scene ends the visit");
