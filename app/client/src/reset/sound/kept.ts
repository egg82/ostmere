// What the sound keeps on this device: the sounds that have started, and the music's gap and what it has heard.
import type { Kept } from "./music";

const SOUNDS = "ashfall.reset.sounds";
const MUSIC = "ashfall.reset.music";

/** Storage is asked for on each use: even naming localStorage can throw. */
interface Device { storage: () => Pick<Storage, "getItem" | "setItem"> }

/** The sounds that have started and were still listed. Null: none are kept. */
export function read(device: Device): Set<string> | null {
  try {
    const held = device.storage().getItem(SOUNDS);
    return held === null ? null : new Set(JSON.parse(held) as string[]);
  } catch {
    return null;
  }
}

export function write(device: Device, started: ReadonlySet<string>): void {
  try { device.storage().setItem(SOUNDS, JSON.stringify([...started])); } catch { /* not kept: the next load takes its list as old */ }
}

export function readKept(device: Device): Kept | null {
  try {
    return JSON.parse(device.storage().getItem(MUSIC) ?? "null") as Kept | null;
  } catch {
    return null;
  }
}

/** False: it could not be written. */
export function writeKept(device: Device, kept: Kept): boolean {
  try {
    device.storage().setItem(MUSIC, JSON.stringify(kept));
    return true;
  } catch {
    return false;
  }
}
