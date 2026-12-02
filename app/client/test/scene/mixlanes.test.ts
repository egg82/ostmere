// Each lane's figure is its own: a mixed card takes turns at its figure only with the mixed cards of its own lane, so a
// person whose lane mixes one card holds that pose the whole round however many other lanes mix beside it.
import { Q } from "../../fixtures/content";
import { fixtureStep } from "../../fixtures/steps";
import { SceneFacts, TURN_ROUND_S } from "../../src/scene/conditions";

const AT = 1_000;
const base = fixtureStep("mid", AT).view;
const template = base.cards.find((c) => c.card === "gather")!;
const mixed = (card: string, share_bp: number) => ({ ...template, card, share_bp, run: "full" as const, by: "mix" as const });
const want = (got: boolean, ok: boolean, what: string): void => { if (got !== ok) throw new Error(`${what}: ${got}, want ${ok}`); };

const laneOf = new Map([["woodcutting", "hands"], ["scavenging_share", "hands"], ["n1_cut", "n1"], ["g_watch", "g_road"],
  ["g_fish", "g_road"]]);
const f = new SceneFacts(laneOf);
f.observe({ ...base, cards: [mixed("woodcutting", 6000), mixed("scavenging_share", 4000), mixed("n1_cut", 10000),
  mixed("g_watch", 23200), mixed("g_fish", 23200)] });
for (let t = 0; t < TURN_ROUND_S; t++) {
  want(f.holds("mix:n1_cut", t, Q), true, `the only mixed card of its lane holds its figure at ${t}`);
  want(f.holds("mix:woodcutting", t, Q), t < 18, `the hands' first card, 60% of the round, at ${t}`);
  want(f.holds("mix:scavenging_share", t, Q), t >= 18, `the hands' second card at ${t}`);
  want(f.holds("mix:g_watch", t, Q), t < 15, `a crew's first card, half of the round, at ${t}`);
  want(f.holds("mix:g_fish", t, Q), t >= 15, `a crew's second card at ${t}`);
}
