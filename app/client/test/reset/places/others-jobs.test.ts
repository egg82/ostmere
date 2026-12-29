// A place's page lists every job done there, somebody else's too (SC24). Theirs says who does it and has its time, no button and no
// press look. In the town, whose other cards are on Tasks, theirs are on the town's page.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("place/hard").view;
const plain: Wire["Card"] = { ...base.cards.find((c) => c.card === "c00")!, settings: [], theirs: null, may_queue: false };
const theirs: Partial<Wire["Card"]> = { theirs: [{ id: "n9", name: "Nine" }], group: null, changes: [], queue_as: null, one_tap: null };
const card = (id: string, at: string, more: Partial<Wire["Card"]> = {}): Wire["Card"] =>
  ({ ...plain, card: id, name: id, at_place: { id: at, name: at }, ...more });
const view = (v: View): View => ({
  ...v, opened: null, ended: [],
  cards: [card("mine", "town"), card("round", "town", { ...theirs, ready_at: v.at + 3600 }), card("here", "l1"), card("there", "l1", theirs),
    card("held", "town", { group: null, changes: [], queue_as: null, one_tap: null, settings: [{ setting: "s", name: "S", at_place: null, option: "a", options: [], counts_from: null }] }),
    card("setting", "l1", { ...theirs, settings: [{ setting: "s", name: "S", at_place: null, option: "a", options: [], counts_from: null }] })],
});

const p = await page(["place/hard"], (server) => {
  const opened = server.open.bind(server);
  server.open = async () => changed(await opened(), view);
});
const rows = () => p.root.querySelectorAll(".place-page .work-card");
const ids = (): string[] => rows().map((r) => r.querySelector(".card-tap")!.dataset["card"]!);
const row = (id: string) => rows().find((r) => r.querySelector(".card-tap")!.dataset["card"] === id)!;
const tap = (id: string) => row(id).querySelector(".card-tap")!;
const shut = (id: string): boolean[] => [tap(id).disabled, row(id).querySelector(".card-more")!.hidden];

p.root.querySelectorAll(".tab[data-tab]").find((t) => t.dataset["tab"] === "town")!.click();
assert.deepEqual(ids(), ["round", "held"], "the town's page has the other's job and the card that only holds a setting, and leaves the rest to Tasks");
assert.deepEqual(shut("held"), [false, false], "its setting is changed there (SC30)");
assert.deepEqual(shut("round"), [true, true]);
assert.equal(row("round").querySelector(".card-whose")!.textContent, "Nine");
assert.equal(row("round").querySelector(".card-foot")!.textContent, "1h", "its time as it runs");

p.root.querySelectorAll(".tab[data-tab]").find((t) => t.dataset["tab"] === "map")!.click();
p.root.querySelectorAll(".place-row").find((r) => r.dataset["place"] === "l1")!.click();
await wait(10);
assert.deepEqual(ids().filter((id) => id !== "round" && id !== "held"), ["here", "there", "setting"]);
assert.deepEqual(shut("here"), [false, false]);
assert.equal(row("here").querySelector(".card-whose")!.textContent, "");
assert.deepEqual(shut("there"), [true, true]);
assert.deepEqual(shut("setting"), [false, false], "a setting is changed on its own card, whoever does it (SC30)");
