// What an edit of the mix does for each skill, on the row of the job that raises it: when its next level comes as things stand and as
// edited.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, wait } from "../../page";
import { nudge, open, press, undo } from "./helpers";

const after = payload<Wire["Preview"]>("preview");
const shown = structuredClone(payload<Wire["Shown"]>("largest_mix"));
const skill = shown.view.skills[0]!;
shown.view.skills = [["k1", "c00"], ["k3", "c00"], ["k2", "c01"]].map(([id, card]) => ({ ...skill, skill: id!, raised_by: [card!] }));
// the player's mix isn't on: what was is asked about too, with the shares as saved
const saved = { ...after, skill_levels: after.skill_levels.map((l) => ({ ...l, then_at: l.now_at })) };
const asSaved = (mix: string): string => JSON.stringify(shown.view.mixes.find((m) => m.mix === mix)!.parts.map((x) => x.share));
const unedited = (a: Wire["Action"]): boolean => a.kind !== "save_mix" || JSON.stringify(a.parts.map((x) => x.share)) === asSaved(a.mix);
const p = await page(["largest_mix"], (server) => {
  server.open = () => Promise.resolve(shown);
  server.preview = (request) => Promise.resolve(request.trying.every(unedited) ? saved : after);
});
press(p.root.querySelectorAll(".th-head .tq-side")[1]!);   // the player's mix: a rule runs the other
await wait(200);
const lines = (row: number): string[] => open(p, row).querySelectorAll(".mt-does > li").map((n) => n.textContent).filter((t) => t.includes("level"));

// with no edit each says its next level once, with nothing to set it against
assert.deepEqual([lines(0), lines(1)], [["Painting level 5 in 3 days", "Mending level 2 in 6 days"], ["Sweeping level 3 in 4 days"]]);

// edited: as it was and as it will be, one of them stopped, and the one it leaves is said once; a row has its own skills alone
nudge(p, 0, "less");
await wait(200);
assert.deepEqual([lines(0), lines(1)], [[
  "Painting level 5 in now 3 \u2192  after 2 days",
  "Mending level 2 now in 6 days \u2192  after over 14 days",
], ["Sweeping level 3 in 4 days"]]);

// undone, the arrows go
undo(p);
await wait(200);
assert.deepEqual(lines(0), ["Painting level 5 in 3 days", "Mending level 2 in 6 days"]);

// past what the forecasts looked at, each is "about"; with no time, nothing of it moved, and it says how far they looked (SC40)
saved.until_at = after.until_at = after.until_at - 13 * 86400;
nudge(p, 0, "less");
await wait(200);
assert.deepEqual(lines(0), [
  "Painting level 5 in now about 3 \u2192  after about 2 days",
  "Mending level 2 now in about 6 days \u2192  after over 1 day",
]);
