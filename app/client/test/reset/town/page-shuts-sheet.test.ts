// A card that is over leaves a place's page with its open sheet shut, so the next Back is the page's own.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { layerOpen } from "../../../src/ui/back";
import { changed, page, payload, wait } from "../page";

const shown = payload<Wire["Shown"]>("place/hard");
const p = await page(["place/hard"]);
p.root.querySelector('.tab[data-tab="map"]')!.click();
p.root.querySelector('.place-row[data-place="l1"]')!.click();
await wait(10);
const tile = p.root.querySelectorAll(".place-page .work-card")[0]!;
const id = tile.querySelector(".card-more")!.dataset["card"]!;
tile.querySelector(".card-more")!.click();
await wait(10);
const sheet = tile.querySelector("dialog")!;
assert.ok(sheet.open);

p.held.take(changed(shown, (view) => ({ ...view, cards: view.cards.filter((c) => c.card !== id) })));
await wait(10);
assert.ok(!p.root.querySelectorAll(".place-page .card-more").some((b) => b.dataset["card"] === id), "its tile is gone");
assert.ok(!sheet.open, "its sheet is shut");
p.root.querySelector(".visit-page > .foot-bar > button")!.click();
await wait(10);
assert.equal(p.root.querySelector(".visit-page"), null);
assert.ok(!layerOpen(), "and nothing is left to take a Back");
