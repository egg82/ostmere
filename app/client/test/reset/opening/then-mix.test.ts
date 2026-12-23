// A tap stops the player's mix for the length of the job. The way in to the day says that it comes back, as today's hands bar does, and its strip goes dim.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload } from "../page";

const base = payload<Wire["Shown"]>("first_day");
const said = async (over: { running: string | null; opened?: null }): Promise<[string, boolean]> => {
  const p = await page(["first_day"], (server) => {
    const mixes = [{ mix: "m", name: "Main", parts: [{ kind: "card" as const, card: "a", share: 10_000, idle: false }], retired: null }];
    const days = [{ ...base.view.days[0]!, active: "m", running: over.running }];
    server.open = () => Promise.resolve({ ...base, view: { ...base.view, mixes, days, parts: ["mix"], ...("opened" in over ? { opened: null } : {}) } } as unknown as Wire["Shown"]);
  });
  const entry = p.root.querySelector(".to-day")!;
  return [entry.querySelector(".to-day-mix")!.textContent, entry.classList.contains("waits")];
};
assert.deepEqual(await said({ running: "m" }), ["Main", false]);
assert.deepEqual(await said({ running: null }), ["Then Main", true]);
assert.deepEqual(await said({ running: null, opened: null }), ["Main", false], "after the opening no tap takes the hands off it");
