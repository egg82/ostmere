// A tapped card takes its inputs in a lump over its few seconds, which the line prints as a rate: that rate alone does not make
// the line red; any other draw on the store (a standing action, a mixed card nothing taps) still does.
import { install } from "../../fake-dom";
import { testContext } from "../../context";
import { Q, R } from "../../../fixtures/content";
import { fixtureStep } from "../../../fixtures/steps";
import type { LedgerLine, View } from "../../../src/api/types";
import { Ledger } from "../../../src/ui/ledger/ledger";
import { keepsOf, NEW_FLAT } from "../../kept";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const AT = 100;
const mid = fixtureStep("mid", AT).view;   // the bench lane taps "shelter", which takes wood

function wood(by: Array<[string, number]>): LedgerLine {
  const net = by.reduce((a, [, n]) => a + n * R, 0);
  return {
    store: "wood", segment: { start: AT, start_value: 14 * Q, rate: net, limit: 0 }, net_per_hour: net,
    contributions: by.map(([runner, n]) => ({ runner, per_hour: n * R })),
    empties_at: null, fills_at: null, falling: true, covered: false, starved: false, cap: 40 * Q, paused: [],
  };
}

function drawn(line: LedgerLine, over: Partial<View> = {}): { alarm: boolean; rate: string } {
  const { ctx } = testContext();
  const part = new Ledger({ ...ctx, keeps: keepsOf({ ...NEW_FLAT, ledger_lines: ["wood"] }, []) });
  part.update({ ...mid, ...over, ledger: [line, ...mid.ledger.filter((l) => l.store === "camp")] }, null);
  part.tick(AT);
  return { alarm: part.root.querySelector(".line")?.classList.contains("alarm") ?? false, rate: part.root.querySelector(".line-rate")?.textContent ?? "" };
}

const lump = drawn(wood([["shelter", -120]]));
expect("a tapped card's lump: the line is not red", lump.alarm, false);
expect("and its rate is still printed", lump.rate !== "", true);
expect("another drain beside the lump: red", drawn(wood([["shelter", -120], ["tend", -60]])).alarm, true);
expect("a drain nothing taps: red (control)", drawn(wood([["tend", -120]])).alarm, true);
expect("the card no longer tapped: red", drawn(wood([["shelter", -120]]), { lanes: mid.lanes.map((l) => ({ ...l, running_card: null })) }).alarm, true);
console.log("ledgerlump ok");
