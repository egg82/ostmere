// The one thing a closed card says when it is short (SC23): in the opening today's row, after it what is still missing.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload } from "../page";

const ITEM = 3_600_000;
const shown = payload<Wire["Shown"]>("thirty_cards");

/** c01's fact with one price of `need` items, `have` of them there. */
async function row(opening: boolean, need: number, have: number | null, one: string | null = "stone"): Promise<string> {
  const made = structuredClone(shown);
  made.view.opened = opening ? { open_parts: ["mix"], open_skills: [] } : null;
  const c = made.view.cards.find((x) => x.card === "c01")!;
  Object.assign(c, { changes: [], matters: "short", price: [{ store: "stones", name: "stones", one, need_units: need * ITEM, have_units: have === null ? null : have * ITEM }] });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  return p.root.querySelectorAll(".card-head").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!.querySelector(".card-fact")!.textContent;
}

assert.equal(await row(true, 12, 1), "stones 12 · have 1");
assert.equal(await row(true, 1, 0), "stones 1 · have 0");
assert.equal(await row(true, 3, null), "stones 3");

assert.equal(await row(false, 3, 2), "Waiting for 1 more stone");
assert.equal(await row(false, 14, 2), "Waiting for 12 more stones");
assert.equal(await row(false, 3, 2, null), "Waiting for 1 more stones", "a word with no plural of its own stays as it is");

// a part of a thing is whole: what is needed rounded up, what there is rounded down
assert.equal(await row(true, 2.2, 1.8), "stones 3 · have 1");
assert.equal(await row(false, 3, 1.8), "Waiting for 2 more stones");
assert.equal(await row(false, 3, 2.8), "Waiting for 1 more stone");
