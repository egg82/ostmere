// A runner a dry store paused resumes at LedgerLine.resumes_at (an hour of its cost): below it the line says what the
// pause needs, though the store may hold some.
import type { LedgerLine } from "../../api/types";
import { sample } from "../page/clock";

/** Items the paused runner on the line waits for at t, or null when none is paused or the store has reached its level.
 * `per`: Scales.quantity_per_item. */
export function pauseNeeds(line: LedgerLine, t: number, per: number): number | null {
  if (line.resumes_at == null || sample(line.segment, t) >= line.resumes_at) return null;
  return Math.ceil(line.resumes_at / per);
}
