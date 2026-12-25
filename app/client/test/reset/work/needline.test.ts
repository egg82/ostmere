// A closed card with an unmet need says the need, in the opening and after it (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { blockedLines, whyNot } from "../../../src/reset/shell/refusal";
import type { ScreenContext } from "../../../src/reset/shell/screen";
import { page, payload } from "../page";

const shown = payload<Wire["Shown"]>("thirty_cards");

const ctx = { word: (key: string, of?: Record<string, string>) => (key === "rule_not" ? `not ${of!["what"]}` : key) } as ScreenContext;

async function row(opening: boolean, change: Partial<Wire["Card"]> = {}): Promise<string> {
  const made = structuredClone(shown);
  made.view.opened = opening ? { open_parts: ["mix"], open_skills: [] } : null;
  const c = made.view.cards.find((x) => x.card === "c01")!;
  Object.assign(c, { changes: [], matters: "need", unmet_need: "Ladder level 3 · have 1", blocked: null, ...change });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  return p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!.querySelectorAll(".card-need").map((n) => n.textContent).join("\n");
}

assert.ok((await row(true)).split("\n").includes("Ladder level 3 · have 1"));
assert.ok((await row(false)).split("\n").includes("Ladder level 3 · have 1"));

// a job that meets a need nobody has says so by the need's name, in the opening too, and its opened card says the same
const absent = { reason: null, unmet: [], halves: [], short: [], waits_for: [], unfelt: "hungry" };
for (const opening of [true, false]) assert.deepEqual((await row(opening, { unmet_need: null, blocked: absent })).split("\n").filter((l) => l.startsWith("not ")), ["not hungry"]);
assert.deepEqual(blockedLines(ctx, absent), ["not hungry"]);
assert.equal(whyNot(ctx, { kind: "refused", why: "busy", blocked: absent, cannot_go: [], view: null }), "not hungry");
