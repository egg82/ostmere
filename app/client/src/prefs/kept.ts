// What this browser keeps for the page. A write it refuses (a private window, blocked site data, a full store) is held
// here instead, so the choice works until the page closes.

export interface Kept {
  get(key: string): string | null;
  /** null forgets the key. */
  set(key: string, value: string | null): void;
}

/** `storage` is asked for on each use: even naming `localStorage` can throw. */
export function keptOn(storage: () => Storage): Kept {
  const refused = new Map<string, string | null>();
  return {
    get(key) {
      const held = refused.get(key);
      if (held !== undefined) return held;
      try { return storage().getItem(key); } catch { return null; }
    },
    set(key, value) {
      try {
        if (value === null) storage().removeItem(key);
        else storage().setItem(key, value);
        refused.delete(key);
      } catch { refused.set(key, value); }
    },
  };
}

/** This device's, one for the page. */
export const device = keptOn(() => localStorage);
