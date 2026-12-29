// How long a question has waited is said in days, as only the day it was asked is kept: nothing on the day itself (SC16).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, wait, type Page } from "../page";

const ago = (days: number) => (v: Wire["View"]): Wire["View"] => ({ ...v, questions: v.questions.map((q) => ({ ...q, asked_days: days, new: false })) });
const said = (p: Page, where: string): string | undefined => p.root.querySelector(`${where} .since-when`)?.textContent;

for (const [days, words] of [[0, ""], [1, "yesterday"], [2, "2 days ago"]] as const) {
  const p = await page(["questions"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), ago(days)); });
  assert.equal(said(p, ".question-row"), words, `${days} days, on its row`);
  p.root.querySelector(".question-row")!.click();
  await wait(20);
  assert.equal(said(p, ".question-text"), words, `${days} days, on its page`);
}

// left open over a dawn, the row and the page both move on with the next view
let dawns = 0;
const p = await page(["questions"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), ago(dawns)); });
p.root.querySelector(".question-row")!.click();
await wait(20);
assert.equal(said(p, ".question-text"), "");
dawns = 1;
await p.actions.open();
await wait(20);
assert.equal(said(p, ".question-text"), "yesterday");
dawns = 2;
await p.actions.open();
p.root.querySelector(".question-screen .foot-bar .quiet-button")!.click();
await wait(20);
assert.equal(said(p, ".question-row"), "2 days ago");
