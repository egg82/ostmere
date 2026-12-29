// A tap on a tile that asks who goes, or for a setting, opens its sheet and sends nothing (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { payload } from "../../page";
import { at, sheet, tap, up, type Card } from "../tiles";

const settings = payload<Wire["Shown"]>("thirty_cards").view.cards.find((c) => c.settings.length > 0)!.settings;
const asks: [string, Partial<Card>][] = [["who goes", { most: 2, least: 1 }], ["a setting", { settings }]];
for (const [what, card] of asks) {
  for (const queue_as of ["tap", "run"] as const) {
    const p = await up(at([{ ...card, queue_as, progress: queue_as === "run" ? { since: 0, done_ms: 0, gain_ms: 0, whole_ms: 1 } : null }]));
    const own = sheet(p, "x0");
    assert.ok(!own.open);
    await tap(p, "x0");
    assert.ok(own.open, `${what}, ${queue_as}: the sheet`);
    assert.deepEqual(p.server.asked, [], `${what}, ${queue_as}: nothing is sent`);
  }
}
