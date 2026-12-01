// The world map's places and their art (contract/town/map.txt, "MAP"; docs/decisions.md, "A world map"): which places are
// revealed, and which variant of its stamp kind each is drawn with. Pure: a variant is a shuffle bag keyed by the save and
// the kind, walked over every place of the kind in content order, so a place keeps its art as others are revealed.
import type { Content, View } from "../../api/types";
import type { Catalog } from "../page/catalog";
import { seeded } from "../ledger/fights";

export type Place = Content["places"][number];
export type Stamp = Place["stamp"];

/** One image of a kind, as /assets/art/map/manifest.json lists it (tools/mapstamps.py), w by h at the base scale. */
export interface StampArt { src: string; w: number; h: number }
export type StampManifest = Partial<Record<Stamp, StampArt[]>>;

/** The id the town is drawn under: a village, the first draw of that kind's bag. */
export const HOME = "";
export const HOME_STAMP: Stamp = "village";

/** The places view.unlocked reveals, in content order. */
export function revealed(catalog: Catalog, view: View): Place[] {
  return catalog.content.places.filter((p) => catalog.unlocked(view, p.reveal.category, p.reveal.id));
}

/** The name `p` is shown under: its label_key, once any labelled_after it names is held; null before then and for a place with no
 * name. The place is drawn and listed as soon as it is revealed; only the name waits. */
export function labelKey(catalog: Catalog, view: View, p: Place): string | null {
  const after = p.labelled_after;
  return p.label_key !== null && (after === null || catalog.unlocked(view, after.category, after.id)) ? p.label_key : null;
}

/** The last of `changes` whose unlock is held, or null: what a place, or the town, is drawn as. */
export function lastHeld(catalog: Catalog, view: View, changes: readonly Place["stamps"][number][]): Place["stamps"][number] | null {
  let held = null;
  for (const s of changes) if (catalog.unlocked(view, s.after.category, s.after.id)) held = s;
  return held;
}

/** The kind `p` is drawn with: the kind of the last of its later stamps whose unlock is held, else its stamp. */
export function shownStamp(catalog: Catalog, view: View, p: Place): Stamp {
  return lastHeld(catalog, view, p.stamps)?.kind ?? p.stamp;
}

/** The kind the town is drawn with: its last held town stamp, else a village. */
export function townStamp(catalog: Catalog, view: View): Stamp {
  return lastHeld(catalog, view, catalog.content.town_stamps)?.kind ?? HOME_STAMP;
}

/** Each place's art (HOME for the town), by place id; a kind the manifest has no art for draws nothing. `shown` is the
 * kind each place is drawn with (its stamp where absent). Every place of the content is walked, revealed or not, and
 * (the town among them, drawing from its town stamps' kinds as well as a village's) draws from the bag of each kind it could ever show, so the i-th draw of a kind is its bag's (i mod n)-th, the bag shuffled
 * afresh each time it is used up, and a place changing kind moves no other place's art. */
export function stampPicks(saveId: number, places: readonly Place[], manifest: StampManifest, shown: ReadonlyMap<string, Stamp> = new Map(),
  townKinds: readonly Stamp[] = []): Map<string, StampArt> {
  const picks = new Map<string, StampArt>();
  const drawn = new Map<Stamp, number>();
  const walk: [string, Stamp[], Stamp][] = [[HOME, [...new Set([HOME_STAMP, ...townKinds])], shown.get(HOME) ?? HOME_STAMP],
    ...places.map((p): [string, Stamp[], Stamp] => [p.place, [...new Set([p.stamp, ...p.stamps.map((s) => s.kind)])], shown.get(p.place) ?? p.stamp])];
  for (const [id, kinds, now] of walk) {
    for (const stamp of kinds) {
      const art = manifest[stamp] ?? [];
      if (art.length === 0) continue;
      const i = drawn.get(stamp) ?? 0;
      drawn.set(stamp, i + 1);
      if (stamp === now) picks.set(id, art[bag(`map|${saveId}|${stamp}|${Math.floor(i / art.length)}`, art.length)[i % art.length]!]!);
    }
  }
  return picks;
}

/** 0 to n - 1 in an order drawn from `key`. */
function bag(key: string, n: number): number[] {
  const draw = seeded(key);
  const order = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(draw() * (i + 1));
    [order[i], order[j]] = [order[j]!, order[i]!];
  }
  return order;
}
