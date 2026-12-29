// The journal is told from what happened by its look, empty or not: the parchment and the hand.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, until, type Page } from "../page";

const words = payload<Wire["BookShown"]>("book/visit_words");
const bare: Wire["BookShown"] = { ...words, chapters: words.chapters.map((c) => ({ ...c, pages: [] })) };

for (const [sent, shape] of [[words, ".book-leaf"], [bare, ".book-empty"]] as const) {
  const p = await page(["book/visit", "book/visit_words"], (s) => { s.book = () => Promise.resolve(sent); });
  p.root.querySelector('.tab[data-tab="book"]')!.click();
  const parts = (): boolean => p.root.querySelector(".book-part") !== null;
  await until(parts);
  const inHand = new Map(sent.chapters.filter((c) => c.part !== "long_work").map(({ part }) => {
    p.root.querySelector(`.book-part[data-part="${part}"]`)!.click();
    if (part === "journal") assert.ok(p.root.querySelector(shape), `control: ${part} is a ${shape}`);
    const up = p.root.querySelectorAll(".book-chronicle, .book-body, .book-open, .bf-faces").filter((n) => !n.hidden);
    assert.equal(up.length, 1, `${part}: one thing is up`);
    return [part, up[0]!.querySelector(".hand") !== null] as const;
  }));
  assert.equal(inHand.get("journal"), true, shape);
  assert.deepEqual([...inHand].filter(([, hand]) => hand).map(([part]) => part), ["journal"], "and no other part has it");
}
