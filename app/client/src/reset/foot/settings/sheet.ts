// The settings, beside "Another device": notifications for this device, on today's row (ui/settings/reminders.ts) with the one kind
// that works listed. It is made as the sheet opens, so nothing is asked of the server or the browser before that, and taken off the
// page as it closes. The kinds are an account's and not the town's: nothing of them is in the view.
import { openSheet } from "../../../ui/back";
import { el } from "../../../ui/dom";
import { ReminderRow, type RowText } from "../../../ui/settings/reminders";
import type { ScreenContext } from "../../shell/screen";
import type { WordId } from "../../shell/words";

/** The blanks the row fills itself, left as they are. */
const KEPT = { n: "{n}", from: "{from}", until: "{until}" };

/** Today's text keys as the sheets' words: `ui.reminders.lead` is `reminders_lead`, a heading under `heading/`. */
function rowText(word: ScreenContext["word"]): RowText {
  const id = (key: string): WordId => {
    const name = key.replace("ui.reminders.", "reminders_");
    return (name === "reminders_heading" || name === "reminders_window" ? `heading/${name}` : name) as WordId;
  };
  return { get: (key) => word(id(key), KEPT), fill: (key, blanks) => word(id(key), blanks as Record<string, string>) };
}

export function showSettings(word: ScreenContext["word"]): void {
  const root = el("dialog", "sheet settings-sheet");
  root.addEventListener("click", (e) => { if (e.target === root) root.close(); });
  root.addEventListener("close", () => root.remove());
  const row = new ReminderRow(rowText(word), undefined, "absence");
  const close = el("button", "quiet-button", word("close"));
  close.type = "button";
  close.addEventListener("click", () => root.close());
  const actions = el("div", "sheet-actions");
  actions.append(close);
  root.setAttribute("aria-label", word("settings"));
  root.append(el("h2", "device-title", word("settings")), row.root, actions);
  document.body.append(root);
  openSheet(root);
  void row.open();
}
