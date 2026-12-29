// The one card's sheet that is open. It stands beside the page's columns and not in its tile: a dialog that is moved with what it stands
// in, or taken off the page, stays open but is modal no more, and tells nobody.
import { openSheet } from "../../ui/back";

let up: HTMLDialogElement | null = null;

/** Opens this sheet over the page that `tile` is on; the one that was open shuts. */
export function openOver(tile: HTMLElement, sheet: HTMLDialogElement): void {
  shutSheet();
  (tile.closest(".game") ?? document.body).append(sheet);
  openSheet(sheet);
  up = sheet;
}

/** The page under it goes, or goes out of reach. */
export function shutSheet(): void {
  const sheet = up;
  up = null;
  if (sheet?.open) sheet.close();
}
