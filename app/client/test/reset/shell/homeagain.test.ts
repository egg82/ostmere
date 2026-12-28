// The home screen is there again as it was after a question's own page. A tab in the rail makes it again, and the frame outlives it: what the
// old one put into the frame goes (SC72, SC77, SC85).
import assert from "node:assert/strict";
import { page, wait } from "../page";

const p = await page(["questions"], () => {
  Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
});
const kept = (): Record<string, number> => ({
  strips: p.root.querySelector(".panel-lead")!.children.length, tabs: p.root.querySelectorAll(".rail .tabs").length, feet: p.root.querySelectorAll(".rail .foot").length,
});

assert.deepEqual(kept(), { strips: 1, tabs: 1, feet: 1 });
let home = p.root.querySelector(".home-screen");
for (const time of ["once", "twice"]) {
  p.root.querySelector(".question-row")!.click();
  await wait(20);
  assert.ok(p.root.querySelector(".home-screen") === null, "the question has the page");
  p.root.querySelector(".question-screen .foot-bar .quiet-button")!.click();
  await wait(20);
  const now = p.root.querySelector(".home-screen");
  assert.ok(now === home, "as it was");
  assert.deepEqual(kept(), { strips: 1, tabs: 1, feet: 1 }, time);
}
for (const time of ["once", "twice"]) {
  p.root.querySelector(".question-row")!.click();
  await wait(20);
  p.root.querySelector(".rail .tabs .tab")!.click();
  await wait(20);
  const now = p.root.querySelector(".home-screen");
  assert.ok(now !== null && now !== home, "made again");
  home = now;
  assert.deepEqual(kept(), { strips: 1, tabs: 1, feet: 1 }, time);
}
