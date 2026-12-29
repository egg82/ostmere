// A card's sheet is modal or shut, and there is one: whatever becomes of its tile, and whatever screen comes.
import assert from "node:assert/strict";
import { payload, wait, type Page } from "../page";
import { fakeDocument } from "../../fake-dom";
import type { Wire } from "../../../src/api/reset";
import { at, row, send, sheet, tap, up } from "../work/tiles";

const scene = payload<Wire["Shown"]>("scene_day").view.scene;
const open = (p: Page): boolean[] => p.root.querySelectorAll("dialog").filter((d) => d.open).map((d) => d.modal);
const list = (p: Page, id: string): string => row(p, id).closest(".work-group")!.className;

for (const wide of [false, true]) {
  const how = wide ? "wide" : "one column";
  const cards = [{}, {}, {}];
  const p = await up(at(cards));
  Object.assign(window, { matchMedia: () => ({ matches: wide, addEventListener: () => undefined }) });

  // the player comes back to the page, and its cards are sorted anew
  await tap(p, "x1", ".card-more");
  const was = list(p, "x1");
  send(p, at([{}, { group: "changed", changes: ["need_met"] }, {}]));
  Object.assign(fakeDocument, { visibilityState: "visible" });
  fakeDocument.fire({ type: "visibilitychange" } as never, false);
  assert.ok(list(p, "x1") !== was, "the tile went to another list");
  assert.deepEqual(open(p), [true], `${how}: its sheet stays as it was`);
  await tap(p, "x2", ".card-more");
  assert.deepEqual(open(p), [true], `${how}: another card's takes its place`);
  assert.ok(sheet(p, "x2").open);

  // a scene comes
  send(p, at(cards, { scene }));
  assert.ok(p.root.querySelector(".scene-screen"), "the scene is up");
  assert.deepEqual(open(p), [], `${how}: none is left under a scene`);
  p.server.act = () => Promise.resolve({ kind: "view", view: at(cards) } as Wire["Shown"]);
  for (let i = 0; i < 20 && p.root.querySelector(".scene-screen"); i++) { p.main().click(); await wait(5); }
  await tap(p, "x2", ".card-more");
  assert.deepEqual(open(p), [true], `${how}: and it opens again after it`);
}
