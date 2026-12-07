// A ledger line as a lesson's trigger (ui/ledger/ledger.ts): the cap rule's (game/hands/caphint.ts) and the dry store's
// (game/hands/dryhint.ts) lessons start from the line that is their subject, its data attributes naming what it is about.
import type { DryCue } from "../../game/hands/dryhint";

/** The cap rule's lesson starts from this line while it is the subject: its trigger, with the store it is about and
 * whether the store is not full yet. */
export function capLine(box: HTMLElement, store: string, on: boolean, soon: boolean): void {
  if (on) Object.assign(box.dataset, { teach: "cap-line", store, soon: soon ? "1" : "0" });
  else if (box.dataset.teach === "cap-line") { delete box.dataset.teach; delete box.dataset.store; delete box.dataset.soon; }
}

/** The dry store's lesson starts from this line while it is the subject: its trigger, with the stopped card and its maker. */
export function dryLine(box: HTMLElement, cue: DryCue | null): void {
  if (cue) Object.assign(box.dataset, { teach: "dry-line", store: cue.store, card: cue.card, maker: cue.maker });
  else if (box.dataset.teach === "dry-line") { delete box.dataset.teach; delete box.dataset.store; delete box.dataset.card; delete box.dataset.maker; }
}
