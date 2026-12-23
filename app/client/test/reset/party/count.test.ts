// Who the board says will go if nobody is sent (SC27, answer 552): the names, and a count of whoever isn't named.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, wait } from "../page";

const board = payload<Wire["Shown"]>("sending/board");

/** The board's line for a party of these names and this many more, a crew's nameless places among them or not. */
async function says(names: string[], unnamed: number): Promise<string> {
  const got: Wire["Shown"] = structuredClone(board);
  const card = got.view.cards.find((c) => c.card === "c20")!;
  card.if_empty = { ...card.if_empty!, going: names.map((name, i) => ({ id: `n${i}`, name })), unnamed };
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
