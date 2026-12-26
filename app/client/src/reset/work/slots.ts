// Where each card stands on the work page. It is taken when the page is opened and held while the player stays, whatever
// becomes of a card, so none moves under them (SC22).
export class Slots<G extends string> {
  private held: Map<G, string[]> | null = null;

  /** `groups` from the top of the page down. Those in `asSent` stand in the server's order, whoever comes. */
  constructor(private readonly groups: readonly G[], private readonly asSent: readonly G[] = []) {}

  /** The page has been opened, and not left. */
  get open(): boolean { return this.held !== null; }

  /** Whether it stands on the page as it was last opened. */
  has(card: string): boolean { return this.at(card) !== undefined; }

  /** The group it stands in. */
  at(card: string): G | undefined { return Array.from(this.held ?? []).find(([, ids]) => ids.includes(card))?.[0]; }

  /** It stands no more, whoever would wait. */
  drop(card: string): void {
    for (const [g, ids] of this.held ?? []) this.held!.set(g, ids.filter((id) => id !== card));
  }

  /** Whether any of these is still to come in, or one that stands is not among them. */
  waits(wanted: ReadonlyMap<string, G>): boolean {
    const stand = Array.from(this.held?.values() ?? []).flat();
    return stand.length !== wanted.size || stand.some((id) => !wanted.has(id));
  }

  /** The next take is an opening of the page. */
  forget(): void { this.held = null; }

  /** `wanted`: the cards there are now, in the server's order, each with the group it would open in. Answers who stands where.
   *  Unless `free`, none comes or goes: those that would wait, and come in together. Those in `kept` are not in the server's
   *  order any more, and stay at the place they had. */
  take(wanted: ReadonlyMap<string, G>, free: boolean, kept: ReadonlySet<string> = new Set()): ReadonlyMap<G, readonly string[]> {
    if (this.held && !free) return this.held;
    const standing = new Set(Array.from(this.held?.values() ?? []).flat());
    const come = Array.from(wanted.keys()).filter((id) => !standing.has(id));
    this.held = new Map(this.groups.map((g) => [g, this.asSent.includes(g) ? this.sent(g, wanted, kept) : [
      ...come.filter((id) => wanted.get(id) === g),   // one that comes in comes at the top
      ...(this.held?.get(g) ?? []).filter((id) => wanted.has(id)),
    ]]));
    return this.held;
  }

  private sent(g: G, wanted: ReadonlyMap<string, G>, kept: ReadonlySet<string>): string[] {
    const ids = Array.from(wanted.keys()).filter((id) => wanted.get(id) === g && !kept.has(id));
    this.held?.get(g)?.forEach((id, i) => { if (kept.has(id)) ids.splice(i, 0, id); });
    return ids;
  }
}
