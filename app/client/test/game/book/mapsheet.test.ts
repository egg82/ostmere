// The map's stamp choices and layout (contract/town/map.txt, "MAP", acceptance 5 and 6): a place's variant is the save's and its
// kind's shuffle bag, walked over every place of the kind, so it is stable as places are revealed and repeats only once
// the pool is used; on every fixed sheet no two stamps cross, every stamp lies inside the sheet, and no label crosses a
// stamp, another label or the edge, a label with no clear spot being left off.
import { crosses, frameOf, placeLabels, stampBoxes, type Box } from "../../../src/game/book/maplayout";
import type { View } from "../../../src/api/types";
import { fixtureContent } from "../../../fixtures/content";
import { fixtureStep } from "../../../fixtures/steps";
import { Catalog } from "../../../src/game/page/catalog";
import { HOME, lastHeld, shownStamp, stampPicks, townStamp, type Place, type StampManifest } from "../../../src/game/book/mapsheet";

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const place = (id: string, stamp: Place["stamp"], east: number, north: number, label = true): Place =>
  ({ place: id, stamp, east, north, reveal: { category: "feature", id }, label_key: label ? `k.${id}` : null, labelled_after: null, over: null, stamps: [], walks: [] });
const arts = (kind: string, n: number, w: number, h: number) => Array.from({ length: n }, (_, i) => ({ src: `${kind}-${i + 1}.png`, w, h }));
const MANIFEST: StampManifest = { village: arts("village", 5, 46, 43), fort: arts("fort", 3, 51, 44), range: arts("range", 4, 273, 133),
  forest: arts("forest", 4, 64, 82) };

// ---------- 5: the picks ----------

const villages = Array.from({ length: 12 }, (_, i) => place(`v${i}`, "village", i - 6, 3));
const all: Place[] = [...villages, place("f1", "fort", 1, -1), place("r1", "range", -2, -2)];
const picks = stampPicks(7, all, MANIFEST);
expect("the same save draws the same art", [...stampPicks(7, all, MANIFEST)].map(([k, a]) => [k, a.src]), [...picks].map(([k, a]) => [k, a.src]));
expect("another save draws differently somewhere", [...stampPicks(8, all, MANIFEST)].some(([k, a]) => picks.get(k)!.src !== a.src), true);
expect("the town is a village: the bag's first draw", picks.has(HOME) && picks.get(HOME)!.src.startsWith("village-"), true);
const firstRound = [HOME, ...villages.slice(0, 4).map((p) => p.place)].map((k) => picks.get(k)!.src);
expect("no two share a variant while the pool lasts", new Set(firstRound).size, 5);
const secondRound = villages.slice(4, 9).map((p) => picks.get(p.place)!.src);
expect("the second round uses every variant again before any repeats", new Set(secondRound).size, 5);
// the content order is what is walked, not what is revealed: a place's art is the same whichever others are revealed
const later = [...all, place("v_late", "village", 4, 4)];
expect("a place keeps its art when another of its kind is added after it", villages.map((p) => stampPicks(7, later, MANIFEST).get(p.place)!.src),
  villages.map((p) => picks.get(p.place)!.src));
expect("a kind with no art draws nothing", stampPicks(7, [place("t1", "tree", 1, 1)], MANIFEST).has("t1"), false);

// ---------- 11: a later stamp ----------

const catalog = new Catalog(fixtureContent);
const holding = (...ids: string[]): View => ({ ...fixtureStep("covered", 100).view, unlocked: ids.map((id) => ({ category: "feature" as const, id })) });
const grows: Place = { ...place("g", "village", 3, 3), stamps: [{ kind: "town", after: { category: "feature", id: "g_two" }, cold: false }, { kind: "city", after: { category: "feature", id: "g_three" }, cold: false }] };
expect("a place shows its stamp before any later one's unlock", shownStamp(catalog, holding(), grows), "village");
expect("a place shows a later stamp once its unlock is held", shownStamp(catalog, holding("g_two"), grows), "town");
expect("the latest held later stamp wins, in the order listed", shownStamp(catalog, holding("g_two", "g_three"), grows), "city");
expect("and a later one held alone still wins over the stamp", shownStamp(catalog, holding("g_three"), grows), "city");
expect("a place with no later stamps shows its stamp", shownStamp(catalog, holding("g_two"), place("h", "fort", 0, 1)), "fort");
const withGrows = [...all, grows, place("v_after", "village", 5, 5)];
const artM: StampManifest = { ...MANIFEST, town: arts("town", 3, 60, 50), city: arts("city", 3, 70, 60) };
const before = stampPicks(7, withGrows, artM), after = stampPicks(7, withGrows, artM, new Map([["g", "town" as const]]));
expect("the drawn art is of the kind shown", [before.get("g")!.src.startsWith("village-"), after.get("g")!.src.startsWith("town-")], [true, true]);
expect("a place changing kind leaves every other place's art as it was",
  withGrows.filter((p) => p.place !== "g").map((p) => after.get(p.place)?.src), withGrows.filter((p) => p.place !== "g").map((p) => before.get(p.place)?.src));
expect("and a kind added later in the content still leaves the earlier places' art", [...stampPicks(7, all, artM)].map(([k, a]) => [k, a.src]),
  [...stampPicks(7, withGrows, artM)].filter(([k]) => k !== "g" && k !== "v_after").map(([k, a]) => [k, a.src]));

// ---------- 11, 12: the town's stamps and a cold change ----------

type Change = Place["stamps"][number];
const abbey: Change = { kind: "abbey", after: { category: "feature", id: "t_abbey" }, cold: false };
const dusk: Change = { kind: "city", after: { category: "feature", id: "t_dusk" }, cold: true };
const townWith = (...t: Change[]): Catalog => new Catalog({ ...fixtureContent, town_stamps: t });
expect("the town is a village with no town stamps", townStamp(catalog, holding("t_abbey")), "village");
expect("and before an entry's unlock is held", townStamp(townWith(abbey, dusk), holding()), "village");
expect("it takes the kind of a held town stamp", townStamp(townWith(abbey, dusk), holding("t_abbey")), "abbey");
expect("the last held entry wins, in the order listed", townStamp(townWith(abbey, dusk), holding("t_dusk", "t_abbey")), "city");
expect("a later one held alone still wins over the village", townStamp(townWith(abbey, dusk), holding("t_dusk")), "city");
expect("a held entry's cold flag is the last held one's", [holding("t_abbey"), holding("t_abbey", "t_dusk")].map((v) => lastHeld(catalog, v, [abbey, dusk])?.cold), [false, true]);
expect("no entry held, no change", lastHeld(townWith(abbey, dusk), holding(), [abbey, dusk]), null);
const townArt: StampManifest = { ...MANIFEST, abbey: arts("abbey", 1, 90, 70) };
const atHome = stampPicks(7, all, townArt, new Map([[HOME, "abbey" as const]]), ["abbey"]);
expect("the town draws the kind it shows", atHome.get(HOME)!.src, "abbey-1.png");
expect("and no place's art moves for it", all.map((p) => atHome.get(p.place)?.src), all.map((p) => stampPicks(7, all, townArt).get(p.place)?.src));
expect("the town draws a village while it is not changed, though it could show an abbey", stampPicks(7, all, townArt, new Map(), ["abbey"]).get(HOME)!.src.startsWith("village-"), true);

// ---------- 6: the layout on fixed sheets ----------

const SHEETS = [{ w: 356, h: 490 }, { w: 2300, h: 1950 }, { w: 1040, h: 650 }];
const LAYOUTS: Record<string, Place[]> = {
  neighbours: [place("a", "village", 1, 0), place("b", "fort", 1, 1), place("c", "range", 0, 1, false), place("d", "forest", -1, 0, false),
    place("e", "village", 2, 1), place("f", "village", 2, 0)],
  reach: [place("n", "fort", 0, 8), place("s", "village", 0, -8), place("e", "range", 8, 0), place("w", "forest", -8, -8)],
  lone: [place("only", "village", 1, 1)],
  stacked: [place("base", "village", 1, 1), { ...place("on", "fort", 1, 1, false), over: "base" }, place("next", "fort", 2, 1), place("far", "range", -2, 2, false),
    place("wide", "range", -3, -2, false), { ...place("mark", "fort", -3, -2, false), over: "wide" }],
};
const LONG = "A very long name for a place that runs on";
let dropped = 0;
for (const [name, places] of Object.entries(LAYOUTS)) {
  for (const s of SHEETS) {
    const spots = [{ id: HOME, east: 0, north: 0, over: null as string | null }, ...places.map((p) => ({ id: p.place, east: p.east, north: p.north, over: p.over }))];
    const frame = frameOf(spots, s.w, s.h, 160);
    const chosen = stampPicks(1, places, MANIFEST);
    const boxes = stampBoxes(new Map(spots.map((p) => [p.id, { art: chosen.get(p.id)!, at: p, over: p.over }])), frame);
    const stamps = [...boxes.values()];
    const at = `${name} at ${s.w}x${s.h}`;
    const ids = [...boxes.keys()];
    expect(`${at}: no two stamps cross, but a stamp over another's and that one`,
      stamps.some((a, i) => stamps.some((b, j) => i < j && crosses(a, b) && !spots.some((p) => p.over !== null && [ids[i], ids[j]].sort().join() === [p.id, p.over].sort().join()))), false);
    for (const p of spots.filter((x) => x.over !== null)) {
      expect(`${at}: ${p.id} lies on ${p.over}'s stamp`, crosses(boxes.get(p.id)!, boxes.get(p.over!)!), true);
      expect(`${at}: ${p.id} is the smaller`, boxes.get(p.id)!.w < boxes.get(p.over!)!.w, true);
      const alone = stampBoxes(new Map(spots.filter((x) => x.id !== p.id).map((x) => [x.id, { art: chosen.get(x.id)!, at: x, over: x.over }])), frame);
      expect(`${at}: the stamp beneath is no smaller for having one on it`, boxes.get(p.over!), alone.get(p.over!));
    }
    expect(`${at}: every stamp is inside the sheet`, stamps.every((b) => b.x >= 0 && b.y >= 0 && b.x + b.w <= s.w && b.y + b.h <= s.h), true);
    const wanted = spots.map((p, i) => ({ id: p.id, beside: boxes.get(p.id)!, w: (i % 2 ? LONG.length : 8) * 8, h: 18 }));
    const labels = placeLabels(wanted, stamps, s.w, s.h, [4, 14, 30]);
    const drawn = [...labels.values()].filter((b): b is Box => b !== null);
    dropped += labels.size - drawn.length;
    expect(`${at}: no label crosses a stamp`, drawn.some((l) => stamps.some((b) => crosses(l, b))), false);
    expect(`${at}: no two labels cross`, drawn.some((a, i) => drawn.some((b, j) => i < j && crosses(a, b))), false);
    expect(`${at}: every label is inside the sheet`, drawn.every((b) => b.x >= 0 && b.y >= 0 && b.x + b.w <= s.w && b.y + b.h <= s.h), true);
    expect(`${at}: the town's label is drawn`, labels.get(HOME) !== null, true);
  }
}
expect("the crowded phone sheet leaves some label off (the check can see a drop)", dropped > 0, true);
// control: the check above sees a crossing when there is one
expect("crosses sees an overlap", crosses({ x: 0, y: 0, w: 10, h: 10 }, { x: 9, y: 9, w: 5, h: 5 }), true);
expect("and not boxes that only touch", crosses({ x: 0, y: 0, w: 10, h: 10 }, { x: 10, y: 0, w: 5, h: 5 }), false);
const noRoom = placeLabels([{ id: "x", beside: { x: 40, y: 40, w: 20, h: 20 }, w: 500, h: 20 }], [], 100, 100, [4]);
expect("a label with no clear spot is left off", noRoom.get("x"), null);
