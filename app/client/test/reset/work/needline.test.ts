// A closed card with an unmet need says the need, in the opening and after it (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload } from "../page";

const shown = payload<Wire["Shown"]>("thirty_cards");

async function row(opening: boolean): Promise<string> {
  const made = structuredClone(shown);
  made.view.opened = opening ? { open_parts: ["mix"], open_skills: [] } : null;
  const c = made.view.cards.find((x) => x.card === "c01")!;
  Object.assign(c, { changes: [], matters: "need", unmet_need: "Ladder level 3 · have 1", blocked: null });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  return p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!.querySelectorAll(".card-need").map((n) => n.textContent).join("\n");
}

assert.ok((await row(true)).split("\n").includes("Ladder level 3 · have 1"));
assert.ok((await row(false)).split("\n").includes("Ladder level 3 · have 1"));
