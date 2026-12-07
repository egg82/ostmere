// A runner a dry store paused resumes only once the store reaches LedgerLine.resumes_at, so below it the line says what the
// pause needs ("paused, needs 6 wood") in the alarm style, whether or not the store is empty; at the level, or with nothing
// paused, it reads as any line.
import { install } from "../../fake-dom";
import { testContext } from "../../context";
import { Q } from "../../../fixtures/content";
import { fixtureStep } from "../../../fixtures/steps";
import type { LedgerLine, View } from "../../../src/api/types";
import { Ledger } from "../../../src/ui/ledger/ledger";
import { keepsOf, NEW_FLAT } from "../../kept";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const AT = 100;
const mid = fixtureStep("mid", AT).view;

function wood(items: number, over: Partial<LedgerLine>): LedgerLine {
  return {
    store: "wood", segment: { start: AT, start_value: items * Q, rate: 0, limit: null }, net_per_hour: 0, contributions: [],
    empties_at: null, fills_at: null, falling: false, covered: false, starved: false, cap: 40 * Q, ...over,
  };
}

function drawn(line: LedgerLine): { eta: string; alarm: boolean } {
  const { ctx } = testContext();
  const part = new Ledger({ ...ctx, keeps: keepsOf({ ...NEW_FLAT, ledger_lines: ["wood"] }, []) });
  const camp = mid.ledger.filter((l) => l.store === "camp");
  const view: View = { ...mid, ledger: [line, ...camp] };
  part.update(view, null);
  part.tick(AT);
  const box = part.root.querySelector(".line");
  return { eta: part.root.querySelector(".line-eta")?.textContent ?? "", alarm: box?.classList.contains("alarm") ?? false };
}

const name = testContext().ctx.catalog.storeLabel("wood");
const paused = drawn(wood(3, { resumes_at: 6 * Q }));
expect("paused below its resume level: the line says what it needs", paused.eta, `paused, needs 6 ${name}`);
expect("and is drawn as an alarm", paused.alarm, true);
expect("at the resume level: an ordinary line", drawn(wood(6, { resumes_at: 6 * Q })).eta.startsWith("paused"), false);
expect("nothing paused: an ordinary line", drawn(wood(3, {})).eta.startsWith("paused"), false);
expect("nothing paused: no alarm", drawn(wood(3, {})).alarm, false);
console.log("ledgerpaused ok");
