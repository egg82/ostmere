// What a record has just opened (SC3): a tab, a place, a store, and the skill pages and boards to come. Its first showing is
// marked until the player opens it, and the server is told once.
import type { Wire } from "../../api/reset";
import type { Actions } from "./actions";

type Light = Wire["Picture"]["light"];

export class Opened {
  private readonly done = new Set<string>();
  private readonly lights = new Set<Light>();

  constructor(private readonly actions: Actions) {}

  /** Still to be marked. `isNew` is what the view says of it. */
  marked(id: string, isNew: boolean): boolean {
    if (!isNew) this.done.delete(id);   // what has grown since it was looked at is new again (SC34)
    return isNew && !this.done.has(id);
  }

  /** The player has it in front of them. */
  open(id: string, isNew: boolean): void { this.openAll([[id, isNew]]); }

  /** The town's picture is in front of them in this light: whoever it draws is met. */
  town(light: Light): void {
    if (this.lights.has(light)) return;
    this.lights.add(light);
    this.actions.look({ town_lights: [light] }).catch(() => { this.lights.delete(light); });
  }

  /** Several at once, told in one request. */
  openAll(shown: readonly (readonly [id: string, isNew: boolean])[]): void {
    const ids = Array.from(new Set(shown.filter(([id, isNew]) => this.marked(id, isNew)).map(([id]) => id)));
    if (ids.length === 0) return;
    for (const id of ids) this.done.add(id);
    // what doesn't arrive is marked again, and told again when it is next opened
    this.actions.look({ other_ids: ids }).catch(() => { for (const id of ids) this.done.delete(id); });
  }
}
