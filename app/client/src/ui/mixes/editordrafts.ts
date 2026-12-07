// The mix editor's kept drafts and a new mix's default name (ui/mixes/editor.ts).
import type { Mix, View } from "../../api/types";
import { freeName } from "../../game/rules/orders";

/** Unsaved edits of saved mixes, by the mix they edit: a close keeps them, the next Edit gets them back while the saved mix
 * is as it was when they were kept; Save and Delete drop them. */
export class Drafts {
  private readonly kept = new Map<string, { saved: string; mix: Mix }>();

  /** The mix a closed editor held, kept when it differs from the saved `from`. */
  keep(from: string, edit: Mix, saved: Mix | undefined): void {
    if (saved && JSON.stringify(saved) !== JSON.stringify(edit)) this.kept.set(from, { saved: JSON.stringify(saved), mix: edit });
    else this.kept.delete(from);
  }

  /** What Edit opens on for saved mix `saved`: its draft when one was kept of this very mix, else the mix. */
  restore(saved: Mix): Mix {
    const draft = this.kept.get(saved.id);
    if (draft?.saved === JSON.stringify(saved)) return draft.mix;
    this.kept.delete(saved.id);
    return saved;
  }

  drop(from: string): void {
    this.kept.delete(from);
  }
}

/** A new mix's name from its tasks, in order ("Forage + Cut wood"), made free of the saved mixes' names; empty with none. */
export function taskName(view: View, labels: readonly string[], max: number): string {
  return labels.length === 0 ? "" : freeName(view, labels.join(" + ").slice(0, max).trim());
}
