// A card's upside {cap} is the cap of the first store it makes (cardrow.ts upsideWords), whole items, read off StoreInfo.cap.
import { install } from "../../fake-dom";
import { fixtureContent } from "../../../fixtures/content";
import type { Card, Content } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";
import { upsideWords } from "../../../src/ui/cards/cardrow";
import { townStep } from "../../../fixtures/game/town/town";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const held = townStep("town").view.cards.find((c) => c.card === "haul");
const store = fixtureContent.store_infos[0];
if (!held || !store) throw new Error("the fixture's town should carry the Haul card and a store");
const per = fixtureContent.scales.quantity_per_item;
const storeId = store.store;

function words(cap: number): string | null {
  const content: Content = {
    ...fixtureContent,
    store_infos: fixtureContent.store_infos.map((s) => (s.store === storeId ? { ...s, cap } : s)),
    card_infos: fixtureContent.card_infos.map((c) => (c.card === "haul" ? { ...c, makes: [storeId], upside_key: "card.haul.up", change_bp: [] } : c)),
    text_entries: [...fixtureContent.text_entries, { key: "card.haul.up", text: "one; the screen takes {cap}" }],
  };
  return upsideWords(new Catalog(content), { ...held, share_bp: 0 } as Card);
}

expect("the line reads the store's cap", words(24 * per), "one; the screen takes 24");
expect("a changed cap changes the number", words(31 * per), "one; the screen takes 31");
