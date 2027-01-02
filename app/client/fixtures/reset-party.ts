// The party board's answers for the fixture page and the tests. The odds are made up here from who goes, so that each party has its own:
// the page itself works none out. The cards are tests/api/reset/made_party.py's.
import type { Wire } from "../src/api/reset";

type View = Wire["View"];
type Odds = Wire["Odds"];
const Q = 3_600_000, DAY = 86_400;
/** Nobody knows the chances of this one. */
const UNKNOWN = "c22";
/** Days in bed and until a full day's work, as made_party.py has them. */
const HURT: Record<string, [number, number][]> = { p16: [[2, 5]], p31: [[-1, 3]] };
/** This one can end in nine ways, and one more when a certain person goes. */
const MANY = "c23";
const MORE = ["The paint runs out before the second coat, and the last yard of it stays grey", "The dog is red", "The kettle is red", "It rains",
  "Somebody paints the window shut", "The brush is lost"];

function oddsOf(card: string, ids: readonly string[]): Odds | null {
  if (card === UNKNOWN) return { known: false, chances: [] };
  if (ids.length === 0) return null;
  const pull = ids.reduce((sum, id) => sum + (Number(id.slice(1)) * 7) % 11, 0);
  const red = Math.min(98, 40 + 6 * ids.length + pull);
  if (card !== MANY) {
    const one = red === 98 ? 1 : 1 + (pull % 3 === 0 ? 1 : 0);
    return { known: true, chances: [{ outcome: "o1", name: "The door is red", percent: red }, { outcome: "o2", name: "The door is pink", percent: 100 - red - one },
      { outcome: "o3", name: "The ladder goes", percent: one }] };
  }
  const chances = [{ outcome: "o1", name: "The door is red", percent: 60 }, { outcome: "o2", name: "The door is pink", percent: 12 + (pull % 5) },
    ...MORE.map((name, i) => ({ outcome: `o${i + 4}`, name, percent: 1 + ((pull + i) % 3) }))];
  if (ids.includes("p06")) chances.push({ outcome: "o11", name: "Wen Attercliffe falls in the tin", percent: 3 });
  const left = 100 - chances.reduce((sum, c) => sum + c.percent, 0);
  return { known: true, chances: [...chances, { outcome: "o3", name: "The ladder goes", percent: left }] };
}

/** What the server would say of `ids` on this card. */
export function partyOf(view: View, card: string, ids: readonly string[]): Wire["Party"] {
  const now = view.cards.find((c) => c.card === card);
  if (!now) throw new Error(`no card ${card} in the view`);
  const along = (id: string): string[] => (now.most === 1 ? [id] : [...ids, id]);
  const room = now.most === 1 || ids.length < now.most;
  const going = ids.map((id) => ({ id, name: view.people.find((p) => p.person === id)?.name ?? id }));
  const kept = view.people.filter((p) => ids.includes(p.person) && p.kept !== null);
  return {
    card, going, along: [], unnamed: 0, odds: oddsOf(card, ids), blocked: null, cannot_go: kept.map((p) => ({ person: p.person, name: p.name, because: p.kept })),
    others: view.people.filter((p) => !ids.includes(p.person)).map((p) => ({
      person: p.person, name: p.name, kept: p.kept, odds: p.kept === null && room ? oddsOf(card, along(p.person)) : null })),
    trip: (ids.includes("p05") ? 3 : 2) * DAY, cold: ids.includes("p05") ? ["p05"] : [], coats: [], food_units: 4 * ids.length * Q,
    fuel: [{ store: "s06", name: "candles", one: "candle", units: 3 * Q }],
    hurts: view.people.flatMap((p) => (HURT[p.person] ?? []).map(([bed, work]) => ({ person: p.person, name: p.name, bed_until: view.at + bed * DAY, work_until: view.at + work * DAY }))),
    bars: [],
  };
}
