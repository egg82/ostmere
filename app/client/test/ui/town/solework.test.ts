// One card to run (issue 933; game/town/town.ts soleWork, ui/town/townstrip.ts, ui/town/personmix.ts): a person keeping their own
// split whose one runnable card the view names (LaneBar.sole_card) has no split to tune, so their row and page read
// "working {card}" in place of the share bar. A second card brings the bar back, and so does the card being taken off.
import type { FakeEl } from "../../fake-dom";
import { install } from "../../fake-dom";
import { pageRig } from "./personrig";
import { townStep } from "../../../fixtures/game/town/town";
import { fixtureContent } from "../../../fixtures/content";
import type { View } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";

install();
Object.assign(globalThis, { ResizeObserver: class { observe(): void { /* no layout here */ } } });

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const catalog = new Catalog(fixtureContent);
const town = townStep("town").view;   // helper: chop 60%, haul 30%; mason: hew 70%, carve 20%
const working = `working ${catalog.cardLabel("chop")}`;

/** The town with the helper on shares, holding `held` of the town mix, and the view naming `sole` as their one card. */
function helper(held: [string, number][], sole: string | null): View {
  const mixes = town.mixes.map((m) => (m.id !== town.running_town_mix_id ? m : {
    ...m, components: [...held.map(([card, bp]) => ({ kind: "card_share" as const, card, share_bp: bp })),
      ...m.components.filter((c) => c.kind !== "card_share" || catalog.laneOf(c.card) !== "helper")] }));
  const lanes = town.lanes.map((l) => (l.lane === "helper" ? { ...l, running_card: null, sole_card: sole } : l));
  return { ...town, mixes, lanes };
}

const helperRow = (root: FakeEl): FakeEl => root.querySelectorAll(".town-person").find((r) => r.dataset.lane === "helper") as FakeEl;
const shown = (n: FakeEl | null | undefined): boolean => n !== null && n !== undefined && !n.hidden;

{  // one card to run: the row and the page say what they work, and no bar is drawn to drag
  const { root, open } = pageRig(helper([["chop", 10000]], "chop"));
  const row = helperRow(root);
  expect("the row draws no split", row.querySelectorAll(".town-split-of .town-shares").length, 0);
  expect("the row reads working the card", row.querySelector(".town-doing")?.textContent, working);
  const page = open(0);
  expect("the page hides the share bar", shown(page.querySelector(".share-bar")), false);
  expect("the page reads working the card", [shown(page.querySelector(".person-working")), page.querySelector(".person-working")?.textContent], [true, working]);
}

{  // a second card to run: the split is the player's again
  const { root, open } = pageRig(helper([["chop", 6000], ["haul", 3000]], null));
  expect("the row draws the split", helperRow(root).querySelectorAll(".town-split-of .town-shares").length, 1);
  const page = open(0);
  expect("the page shows the share bar and no working line", [shown(page.querySelector(".share-bar")), shown(page.querySelector(".person-working"))], [true, false]);
}

{  // the one card taken off: the person idles, which the split says, so it is drawn
  const { root } = pageRig(helper([], "chop"));
  expect("the row draws the split", helperRow(root).querySelectorAll(".town-split-of .town-shares").length, 1);
}
