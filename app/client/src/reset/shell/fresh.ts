// What a record has just opened (SC3): a tab, a place, a store, and the skill pages and boards to come. Its first showing is
// marked until the player opens it, and the server is told once.
import type { Actions } from "./actions";

export class Opened {
  private readonly done = new Set<string>();

  constructor(private readonly actions: Actions) {}

  /** Still to be marked. `isNew` is what the view says of it. */
  marked(id: string, isNew: boolean): boolean {
    if (!isNew) this.done.delete(id);   // what has grown since it was looked at is new again (SC34)
    return isNew && !this.done.has(id);
  }

  /** The player has it in front of them. */
  open(id: string, isNew: boolean): void {
    if (!this.marked(id, isNew)) return;
    this.done.add(id);
    // one that doesn't arrive is marked again, and told again when it is next opened
    this.actions.look({ other_ids: [id] }).catch(() => { this.done.delete(id); });
  }
}
