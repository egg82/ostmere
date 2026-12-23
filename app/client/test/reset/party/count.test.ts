// Who the board says will go if nobody is sent (SC27, answers 552 and 556): the names, those who go along after those
// who fill the places, and a count of whoever isn't named.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, wait } from "../page";

const board = payload<Wire["Shown"]>("sending/board");

/** The board's line for a party of these names, these going along and this many more. */
async function says(names: string[], unnamed: number, along: string[] = []): Promise<string> {
  const got: Wire["Shown"] = structuredClone(board);
  const card = got.view.cards.find((c) => c.card === "c20")!;
  card.if_empty = { ...card.if_empty!, going: names.map((name, i) => ({ id: `n${i}`, name })), along, unnamed };
  card.usual = names.map((_, i) => `n${i}`);
  const p = await page([], (s) => { s.open = () => Promise.resolve(got); });
  p.root.querySelectorAll(".card-head").find((h) => h.dataset["card"] === "c20")!.click();
  await wait();
  return p.root.querySelector(".party-empty")!.textContent;
}

assert.equal(await says(["Ann", "Ben", "Cat"], 0), "If you send nobody, Ann, Ben, and Cat will go.");
assert.equal(await says(["Ann", "Ben"], 2), "If you send nobody, Ann, Ben and 2 others will go.");
assert.equal(await says(["Ann", "Ben"], 1), "If you send nobody, Ann, Ben and 1 other will go.");
assert.equal(await says([], 3), "If you send nobody, 3 people will go.");
assert.equal(await says([], 1), "If you send nobody, 1 person will go.");
assert.equal(await says(["Ann"], 0, ["you"]), "If you send nobody, Ann and you will go.");
assert.equal(await says(["Ann", "Ben"], 0, ["you"]), "If you send nobody, Ann, Ben, and you will go.");
assert.equal(await says(["Ann"], 0, ["the carters"]), "If you send nobody, Ann and the carters will go.");
assert.equal(await says(["Ann"], 2, ["the carters"]), "If you send nobody, Ann, the carters and 2 others will go.");
assert.equal(await says(["Ann", "Ben"], 1, ["you"]), "If you send nobody, Ann, Ben, you and 1 other will go.");
assert.equal(await says([], 1, ["you"]), "If you send nobody, you and 1 other will go.");
