// Where each card stands on the work page. It is taken when the page is opened and held while the player stays, whatever
// becomes of a card, so none moves under them (SC22).
export class Slots<G extends string> {
  private held: Map<G, string[]> | null = null;

  /** `groups` from the top of the page down. */
  constructor(private readonly groups: readonly G[]) {}

  /** The next take is an opening of the page. */
  forget(): void { this.held = null; }

  /** `wanted`: the cards there are now, in the server's order, each with the group it would open in. Answers who stands where. */
  take(wanted: ReadonlyMap<string, G>): ReadonlyMap<G, readonly string[]> {
    const standing = new Set(Array.from(this.held?.values() ?? []).flat());
    const come = Array.from(wanted.keys()).filter((id) => !standing.has(id));
    this.held = new Map(this.groups.map((g) => [g, [
      ...come.filter((id) => wanted.get(id) === g),   // one that comes in comes at the top
      ...(this.held?.get(g) ?? []).filter((id) => wanted.has(id)),
    ]]));
    return this.held;
  }
}
