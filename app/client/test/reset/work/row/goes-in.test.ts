// A card that goes by itself says when, under what it waits for, and at the foot of its party in place of a bare refusal (EN89).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { openSheetOf, page, payload, wait } from "../../page";

const shown = payload<Wire["Shown"]>("thirty_cards");

async function lines(change: Partial<Wire["Card"]>): Promise<string[]> {
  const made = structuredClone(shown);
  const c = made.view.cards.find((x) => x.card === "c01")!;
  Object.assign(c, { changes: [], price: [], blocked: null, unmet_need: null, unmet_halves: null, goes_at: null, ...change });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  return p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!.querySelectorAll(".card-need").map((n) => n.textContent);
}

const later = shown.view.at + 2 * 86_400;
const still = await lines({}), alone = await lines({ goes_at: later });
assert.equal(alone.length, still.length + 1);
assert.ok(alone.at(-1)!.startsWith("Goes again in "));
assert.deepEqual((await lines({ goes_at: later, unmet_need: "1 more needed" })).map((l) => l.split(" in ")[0]).filter((l) => !still.includes(l!)), ["1 more needed", "Goes again"]);

const board = payload<Wire["Shown"]>("sending/board");
const between = structuredClone(board);
Object.assign(between.view.cards.find((x) => x.card === "c21")!, { goes_at: board.view.at + 2 * 86_400 });
const sending = await page(["sending/board"], (s) => {
  const { party } = s;
  s.open = () => Promise.resolve(between);
  s.party = async (r) => {
    const got = await party(r);
    assert.ok(got.kind === "party");
    return { ...got, party: { ...got.party, cannot_go: [], blocked: { reason: "That can't be done now.", unmet: [], halves: [], short: [], waits_for: ["days"], unfelt: null } } };
  };
});
sending.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c21")!.click();
await wait();
const note = openSheetOf(sending).querySelector(".party-note")!.textContent;
assert.ok(note.startsWith("Goes again in "), note);

// with nobody who could go by themselves, the board says when all the same, not that nobody goes unless they are sent
Object.assign(between.view.cards.find((x) => x.card === "c21")!, { if_empty: null, unfilled: null });
const short = await page(["sending/board"], (s) => { s.open = () => Promise.resolve(between); });
short.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c21")!.click();
await wait();
const board2 = openSheetOf(short).textContent;
assert.ok(board2.includes("Goes again in ") && !board2.includes("Nobody goes unless you send them"), board2);
