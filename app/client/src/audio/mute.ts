// "Sound on this device": a per-device choice (prefs/kept.ts). On by default, and on where storage cannot be read;
// only an explicit off is kept.
import { device, keptOn } from "../prefs/kept";

export interface SoundSwitch {
  /** True when sound is allowed on this device. */
  get(): boolean;
  set(on: boolean): void;
}

const KEY = "ashfall.sound";

export function browserSoundSwitch(storage?: () => Storage): SoundSwitch {
  const kept = storage ? keptOn(storage) : device;
  return {
    get: () => kept.get(KEY) !== "0",
    set: (on) => kept.set(KEY, on ? null : "0"),
  };
}
