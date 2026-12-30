// An open that goes out beside a press: what was pressed stays shown while its answer is out, and an answer older than what is held
// changes nothing.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { Reply } from "../../../src/reset/shell/server";
import { page, payload, wait } from "../page";

const { view: big } = payload<Wire["Shown"]>("largest_mix"), day = big.days[0]!;
const before: Wire["View"] = { ...big, days: [{ ...day, active: null, running: null, job: null }, ...big.days.slice(1)] }, mix = big.mixes[0]!.mix;
const after: Wire["View"] = { ...before, actions: before.actions + 1, days: [{ ...day, active: mix, running: null, job: null }, ...big.days.slice(1)] };

for (const last of ["open", "act"] as const) {
  const p = await page(["largest_mix"]);
  p.held.take({ kind: "view", view: before });
  const going: Record<string, (r: Reply) => void> = {};
  p.server.open = () => new Promise((done) => { going["open"] = done; });
  p.server.act = () => new Promise((done) => { going["act"] = done; });
  const shown = (): (string | null)[] => { const l = p.held.latest!; assert.equal(l.kind, "view"); return l.kind === "view" ? [l.view.days[0]!.active] : []; };
  void p.actions.open();
  await wait(5);
  void p.actions.act({ kind: "run_mix", owner: day.owner, mix });
  await wait(5);
  assert.deepEqual([shown(), Object.keys(going)], [[mix], ["open", "act"]], "shown at once, and sent beside the open");
  const answers = { open: before, act: after };
  for (const which of last === "open" ? ["act", "open"] as const : ["open", "act"] as const) {
    going[which]!({ kind: "view", view: answers[which] });
    await wait(5);
    assert.deepEqual(shown(), [mix], `${which} came, ${last} last`);
  }
  assert.equal(p.held.view!.actions, after.actions);
}
