// A runner a dry store paused resumes only once the store reaches LedgerLine.resumes_at, so below it the line says what the
// pause needs ("paused, needs 6 wood") in the alarm style, whether or not the store is empty; at the level, or with nothing
// paused, it reads as any line.
import { install } from "../../fake-dom";
import { testContext } from "../../context";
import { fixtureContent, Q } from "../../../fixtures/content";
import { fixtureStep } from "../../../fixtures/steps";
import type { LedgerLine, View } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";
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
    empties_at: null, fills_at: null, falling: false, covered: false, starved: false, cap: 40 * Q, paused: [], ...over,
  };
}

function drawn(line: LedgerLine, over: Partial<View> = {}, catalog = new Catalog(fixtureContent)): { eta: string; alarm: boolean } {
  const { ctx } = testContext(undefined, catalog);
  const part = new Ledger({ ...ctx, keeps: keepsOf({ ...NEW_FLAT, ledger_lines: ["wood"] }, []) });
  const camp = mid.ledger.filter((l) => l.store === "camp");
  const view: View = { ...mid, ledger: [line, ...camp], ...over };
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

// Starved and refilling: a drain paused on the line resumes into a fall (LedgerLine.paused), so the store runs dry again;
// the line says so, and names the drain. At 0 it reads "ran dry"; paused but not starved, "paused, needs". The queue
// taps the stool, which takes wood, so a dry wood store holds back the player's work (ledger.ts, red); with no order card
// for wood, the line names its drain rather than offering a rule.
const drain = { runner: "shelter", per_hour: -2 * Q, resume_at: 6 * Q };
const refilling = (items: number, starved: boolean): LedgerLine =>
  wood(items, { segment: { start: AT, start_value: items * Q, rate: 100, limit: 40 * Q }, net_per_hour: 100, covered: true, starved, resumes_at: 6 * Q, paused: [drain] });
const queued: Partial<View> = { queue: [{ verb: { kind: "tap_card", card: "stool" }, until: { kind: "after_time", at: 0 } }] };
const unoffered = new Catalog({ ...fixtureContent, order_cards: fixtureContent.order_cards.filter((c) => c.store !== "wood") });
const shelter = unoffered.runnerLabel("shelter", mid);
const redry = drawn(refilling(3, true), queued, unoffered);
expect("starved and refilling: it keeps running dry, and the drain", redry.eta, `keeps running dry, needs 6 ${name} · ${shelter}`);
expect("and is drawn as an alarm", redry.alarm, true);
expect("starved at 0: ran dry", drawn(refilling(0, true), queued, unoffered).eta, `ran dry · ${shelter}`);
expect("paused, not starved: what the pause needs", drawn(refilling(3, false), queued, unoffered).eta, `paused, needs 6 ${name}`);
console.log("ledgerpaused ok");
