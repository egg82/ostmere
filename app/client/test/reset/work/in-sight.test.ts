// A card that says why the goal's work is waiting has its text in sight on the work page, with nothing to open (SC24).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload } from "../page";

const shown = payload<Wire["Shown"]>("thirty_cards");

async function why(in_sight: boolean): Promise<{ hidden: boolean; text: string[] }> {
  const made = structuredClone(shown);
  Object.assign(made.view.cards.find((x) => x.card === "c01")!, { in_sight, paragraphs: ["One side waits.", "So does the next."], links: [] });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  const box = p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!.querySelector(".card-why")!;
  return { hidden: box.hidden, text: box.querySelectorAll("p").map((n) => n.textContent ?? "") };
}

assert.deepEqual(await why(true), { hidden: false, text: ["One side waits.", "So does the next."] });
assert.deepEqual(await why(false), { hidden: true, text: [] });
