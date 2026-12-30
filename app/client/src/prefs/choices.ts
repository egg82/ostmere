// How this device shows the page (SC79): kept per device, never on the account, and only what the player picked, so a
// better default later reaches everybody who never chose. A value the page doesn't know counts as not picked. Sound's
// on and off has its own key (audio/mute.ts).
import { device, type Kept } from "./kept";

/** A level of sound, 0 to 100 in steps of 5 (SC65). */
const LEVELS: readonly number[] = Array.from({ length: 21 }, (_, i) => i * 5);

export const CHOICES = {
  size: [1, 1.2, 1.4],
  journal: ["hand", "plain"],
  motion: ["on", "off"],
  music: LEVELS,
  ambience: LEVELS,
  buttons: LEVELS,
  plays: ["seldom", "sometimes", "often"],
} as const;

export type Setting = keyof typeof CHOICES;
export type Chosen = { [K in Setting]?: (typeof CHOICES)[K][number] };

const KEY = "ashfall.prefs";

export function chosen(kept: Kept = device): Chosen {
  let data: unknown;
  try { data = JSON.parse(kept.get(KEY) ?? "{}"); } catch { return {}; }
  if (typeof data !== "object" || data === null) return {};
  // `others` was one level for what are now two: each starts from it, until the next choice writes them both
  const { others } = data as Record<string, unknown>;
  const stored: Record<string, unknown> = { ambience: others, buttons: others, ...data };
  return Object.fromEntries(Object.entries(CHOICES)
    .filter(([setting, values]) => (values as readonly unknown[]).includes(stored[setting]))
    .map(([setting]) => [setting, stored[setting]])) as Chosen;
}

export function choose<K extends Setting>(setting: K, value: (typeof CHOICES)[K][number], kept: Kept = device): void {
  kept.set(KEY, JSON.stringify({ ...chosen(kept), [setting]: value }));
}
