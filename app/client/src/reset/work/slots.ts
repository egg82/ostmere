// Where each card stands on the work page. It is taken when the page is opened and held while the player stays, whatever
// becomes of a card, so none moves under them (SC22).
export class Slots<G extends string> {
  private held: Map<G, string[]> | null = null;

  /** `groups` from the top of the page down. Those in `asSent` stand in the server's order, whoever comes. */
  constructor(private readonly groups: readonly G[], private readonly asSent: readonly G[] = []) {}

  /** The page has been opened, and not left. */
  get open(): boolean { return this.held !== null; }

  /** Whether it stands on the page as it was last opened. */
  has(card: string): boolean { return Array.from(this.held?.values() ?? []).some((ids) => ids.includes(card)); }

  /** Whether any of these is still to come in, or one that stands is not among them. */
  waits(wanted: ReadonlyMap<string, G>): boolean {
    const stand = Array.from(this.held?.values() ?? []).flat();
    return stand.length !== wanted.size || stand.some((id) => !wanted.has(id));
  }

  /** The next take is an opening of the page. */
  forget(): void { this.held = null; }

  /** `wanted`: the cards there are now, in the server's order, each with the group it would open in. Answers who stands where.
   *  Unless `free`, none comes or goes: those that would wait, and come in together. */
  take(wanted: ReadonlyMap<string, G>, free: boolean): ReadonlyMap<G, readonly string[]> {
    if (this.held && !free) return this.held;
    const standing = new Set(Array.from(this.held?.values() ?? []).flat());
    const come = Array.from(wanted.keys()).filter((id) => !standing.has(id));
    this.held = new Map(this.groups.map((g) => [g, this.asSent.includes(g) ? Array.from(wanted.keys()).filter((id) => wanted.get(id) === g) : [
      ...come.filter((id) => wanted.get(id) === g),   // one that comes in comes at the top
      ...(this.held?.get(g) ?? []).filter((id) => wanted.has(id)),
    ]]));
    return this.held;
  }
}
