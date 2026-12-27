// Who the player has pinned (SC72), kept in this browser; the wire has no place for one. Read on each use, so that every page says the same.
const KEY = "ostmere.reset.pins";
/** The pins that couldn't be kept: they hold while the page is open, wherever they are looked at. */
let unkept: readonly string[] | null = null;

export class Pins {
  /** `storage` is asked for on each use: even naming `localStorage` can throw. */
  constructor(private readonly storage: () => Storage = () => localStorage) {}

  all(): ReadonlySet<string> {
    if (unkept) return new Set(unkept);
    try {
      const got: unknown = JSON.parse(this.storage().getItem(KEY) ?? "[]");
      return new Set(Array.isArray(got) ? got.filter((x): x is string => typeof x === "string") : []);
    } catch { return new Set(); }
  }

  turn(person: string): void {
    const pins = new Set(this.all());
    if (!pins.delete(person)) pins.add(person);
    try {
      this.storage().setItem(KEY, JSON.stringify([...pins]));
      unkept = null;
    } catch { unkept = [...pins]; }
  }
}
