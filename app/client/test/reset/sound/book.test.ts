// A scene read again in the Book starts no sound (SC62): the Book puts its lines up and tells the sound of none.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { hearCues } from "../../../src/reset/sound/cues";
import { page, payload, wait } from "../page";

const words = payload<Wire["BookShown"]>("book/visit_words");
const said = payload<Wire["DayShown"]>("book/day").said;
const p = await page(["book/read", "book/visit_words"], (server) => {
  server.book = () => Promise.resolve(words);
  server.day = ({ page_id }) => Promise.resolve({ kind: "day", page_id, said });
});
const told: string[] = [];
hearCues({ open: (_, lines) => { told.push(...lines); }, show: (lines) => { told.push(...lines); } });
for (const tab of ["work", "book"]) {
  p.root.querySelector(`.tab[data-tab="${tab}"]`)!.click();
  await wait(10);
}
const read = p.root.querySelectorAll(".chron-line").map((n) => n.textContent);
assert.ok(said.every((l) => read.some((text) => text.includes(l.text))), "the scene's lines are on screen");
assert.deepEqual(told, []);
