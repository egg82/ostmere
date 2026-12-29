// The note beside the settings (SC79), once it has been shown: the account is then past it, so no later view has it, and this page keeps
// it up until it is dismissed.
import { httpApi } from "../../api/api";
import type { Wire } from "../../api/reset";
import { NEW_ACCOUNT } from "../../game/account/keeps";

type Note = Wire["Note"];

export class Mention {
  private kept: Note | null = null;

  /** The view's notes, and the one kept. */
  among(view: Wire["View"]): readonly Note[] {
    const kept = this.kept;
    return kept && !view.notes.some((n) => n.line === kept.line) ? [...view.notes, kept] : view.notes;
  }

  /** A note has been put on screen. A flag that doesn't arrive leaves the account to be sent the note again. */
  shown(n: Note): void {
    if (this.kept || n.beside?.to !== "part" || n.beside.id !== "settings") return;
    this.kept = n;
    httpApi.putMePresentation({ ...NEW_ACCOUNT, reminder_mentioned: true }).catch(() => undefined);
  }
}
