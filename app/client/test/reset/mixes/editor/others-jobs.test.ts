// A job of a crew that the player isn't in never stands on Tasks, in its number or its "new", on its line to a place, or in the
// player's "Add job". A job of their own crew is theirs.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { newCards } from "../../../../src/reset/work/work";
import { changed, page, payload } from "../../page";
import { all, newMix, one, press } from "./helpers";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("thirty_cards").view;
const plain: Wire["Card"] = { ...base.cards[0]!, group: "could_start", changes: ["first_shown"], crews_job: false, theirs: null, mixable: true, most: 0, at_place: null };
const card = (id: string, name: string, more: Partial<Wire["Card"]> = {}): Wire["Card"] => ({ ...plain, card: id, name, ...more });
const view = (v: View): View => ({
  ...v, opened: null, queued: [], queued_on: null, ended: [], notes: [], days: v.days.map((d, i) => (i === 0 ? { ...d, may_add: ["ours"] } : d)),
  cards: [
    card("mine", "Forage"), card("theirs", "Forage", { crews_job: true, theirs: [] }), card("ours", "Cut", { crews_job: true }),
    card("away", "Dig", { crews_job: true, theirs: [], group: null, changes: [], at_place: { id: "far", name: "Far" } }),
    card("named", "Learn", { theirs: [], group: null, changes: [] }),
  ],
});

const p = await page(["mixes/small"], (server) => {
  const opened = server.open.bind(server);
  server.open = async () => changed(await opened(), view);
});
const rows = (): string[] => p.root.querySelector(".work-page")!.querySelectorAll(".card-more").map((c) => c.dataset["card"]!).sort();
assert.deepEqual(rows(), ["mine", "ours"], "their own job and their crew's, and no other crew's");
assert.equal(p.root.querySelector('.tab[data-tab="work"]')!.querySelector(".tab-new")!.textContent, "2 New", "neither the number nor the mark counts it");
assert.equal(newCards(view((await p.server.open() as { view: View }).view)), 2);
assert.equal(p.root.querySelector(".standing")!.hidden, true, "no line to a place for it");

const offeredJobs = (): string[] => all(p, ".mix-tile").map((t) => t.dataset["part"]!).filter((id) => id.startsWith("card:")).sort();
press(one(p, ".th-edit"));
press(one(p, ".mt-add"));
assert.deepEqual(offeredJobs(), ["card:mine", "card:ours"], "nor in Add job, nor a job that names another person");

// a new mix offers no more than an old one
const fresh = await page(["mixes/small"], (server) => {
  const opened = server.open.bind(server);
  server.open = async () => changed(await opened(), view);
});
press(one(fresh, ".th-edit"));
newMix(fresh);
assert.equal(one(fresh, ".mt-mix > .th-name").textContent, "New mix", "control: it is a new one");
if (one(fresh, ".mt-offer").hidden) press(one(fresh, ".mt-add"));
assert.deepEqual(all(fresh, ".mix-tile").map((t) => t.dataset["part"]!).filter((id) => id.startsWith("card:")).sort(), ["card:mine", "card:ours"], "nor in a new mix");
