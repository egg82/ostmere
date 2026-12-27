// On a crew's own day a line that waits stays at its share and says what it is short of in a job's words (823, SC41), with a mix of its
// own and without one.
import assert from "node:assert/strict";
import { changed, choose, page, wait } from "../../page";
import type { View } from "../rules";
import { all, open as openRow, press } from "../editor/helpers";

const SAID = "Not enough planks: 3 more needed";
const short = { reason: null, unmet: [], halves: [], short: [{ store: "planks", name: "planks", one: null, units: 3 * 3_600_000 }], waits_for: [], unfelt: null };

const open = async (mixed: boolean) => {
  const p = await page(["mixes/small"], (server) => {
    const sent = server.open.bind(server);
    server.open = async () => changed(await sent(), (v): View => {
      const mix = mixed ? v.mixes[0]!.mix : null;
      const first = v.mixes[0]!.parts.find((x) => x.kind === "card")!;
      const card = mixed ? first.card : v.cards[1]!.card;
      const crew = { ...v.days[0]!, owner: "crew", name: "Stone crew", kind: "crew" as const, active: mix, running: mix, job: null, rules: [], holding: [], passed: [], and_waits: [], rule_on: null,
        job_parts: mixed ? [] : [{ card, share: 6000 }], line_waits: [{ card, blocked: short }] };
      return { ...v, days: [v.days[0]!, crew] };
    });
  });
  press(all(p, ".th-edit")[0]!);
  await wait(20);
  choose(p, ".mix-head .head-pick", "crew");
  await wait(20);
  return p;
};
/** The rows that say it, each as often as it does. */
const saying = (p: Awaited<ReturnType<typeof open>>, rows: string): string[] => all(p, rows).flatMap((n) => n.textContent.split(SAID).slice(1).map(() => n.textContent));

let p = await open(false);
const lines = saying(p, ".mix-rows .mt-part");
assert.equal(lines.length, 1, all(p, ".mix-rows .mt").map((n) => n.textContent).join("|"));
assert.ok(lines[0]!.includes("60%"), lines[0]);

p = await open(true);
assert.equal(saying(p, ".mix-rows .mt[data-part]").length, 1, all(p, ".mix-rows .mt").map((n) => n.textContent).join("|"));
// open or closed, the row says it
openRow(p, 1);
await wait(20);
assert.equal(saying(p, ".mix-rows .mt[data-part]").length, 1);
