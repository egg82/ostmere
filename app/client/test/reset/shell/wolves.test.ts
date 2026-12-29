// Where a store is opened up, one line says how often raids come and what tonight's would take (ruling 600.1).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { openStores, page, payload } from "../page";

const SAID = "Raids come often.";
const shown = structuredClone(payload<Wire["Shown"]>("mixes/small"));
const [hit, other] = shown.view.stores.filter((s) => s.now && s.rated);
Object.assign(hit!, { wolves: SAID });
const p = await page(["mixes/small"], (server) => { server.open = () => Promise.resolve(shown); });
openStores(p.root);
const row = (store: string) => p.root.querySelector(`.store-row[data-store="${store}"]`)!;
row(hit!.store).querySelector(".store-top")!.click();
const line = row(hit!.store).querySelector(".rate-raid")!;
assert.equal(line.textContent, SAID);
assert.equal(line.parentElement, row(hit!.store).querySelector(".rate-list"), "shut and opened with the store's rows");
assert.ok(!row(hit!.store).querySelector(".store-rate")!.textContent.includes(SAID), "no part of the rate");
assert.equal(row(other!.store).querySelector(".rate-raid"), null);
