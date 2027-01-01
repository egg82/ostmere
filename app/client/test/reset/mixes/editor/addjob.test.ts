// "Add job" says what an hour of a job that never ends takes and makes, and says once that it is for an hour (SC46); each day's list has
// its own jobs alone.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page } from "../../page";
import { all, one, press } from "./helpers";

const M = 3_600_000;
const takes = (store: string, need: number, have: number): Wire["Price"] => ({ store, name: store, one: null, need_units: need * M, have_units: have * M, laid_units: 0, gathering: null });
const makes = (store: string, n: number): Wire["Amount"] => ({ store, name: store, one: null, units: n * M });
const hour = (price: Wire["Price"][], made: Wire["Amount"][]): Wire["Card"]["hour"] => ({ price, makes: made });

const p = await page(["mixes/small"], (server) => {
  const opened = server.open.bind(server);
  server.open = async () => changed(await opened(), (v) => {
    const card = v.cards.find((c) => c.mixable && c.most === 0)!, like = v.stores.find((s) => s.now)!;
    const store = (name: string, have: number): Wire["Store"] => ({ ...like, store: name, name, cap: 90 * M, now: { since: v.at, value: have * M, rate: 0, limit: 90 * M } });
    const job = (id: string, name: string, more: Partial<Wire["Card"]>): Wire["Card"] => ({ ...card, card: id, name, gives: [], hour: null, round_hour: null, ...more });
    return {
      ...v,
      stores: [...v.stores, store("damp", 2), store("roots", 4), { ...store("ash", 90), made_by: ["y2"] }],
      cards: [...v.cards,
        job("y0", "Dig", { hour: hour([takes("damp", 6, 2)], [makes("roots", 6), makes("ash", 4)]) }),
        job("y1", "Rake", { hour: hour([takes("damp", 1, 2)], [makes("roots", 0.004)]) }),
        job("y2", "Mend", { gives: [{ id: "ash", name: "ash" }] }),
        job("y4", "Fetch", { round_hour: hour([takes("damp", 1, 2)], [makes("roots", 12), makes("ash", 1)]) }),
        job("y3", "Dig", { hour: hour([], [makes("roots", 3)]), crews_job: true })],
    };
  });
});
press(one(p, ".th-edit"));
press(one(p, ".mt-add"));
const tile = (id: string) => all(p, ".mix-tile").find((t) => t.dataset["part"] === `card:${id}`);
const said = (id: string): [string, boolean][] => tile(id)!.querySelectorAll(".tile-hour > span").map((n) => [n.textContent, n.classList.contains("short")]);

assert.deepEqual(said("y0"), [["damp \u22126", true], ["roots +6", false], ["ash full", false]], "red where the store holds less than an hour takes");
assert.deepEqual(said("y1"), [["damp \u22121", false]], "a rate under 0.01 is left out");
assert.deepEqual(said("y4"), [["damp \u22121", false], ["roots +12", false], ["ash full", false]], "a job whose round comes again says it by the hour too");
assert.deepEqual(said("y2"), [], "a job that ends: its name alone");
assert.equal(tile("y2")!.textContent.trim(), "Mend", "and no full mark, though its store is full");
const titles = all(p, ".mt-offer > .group-title").filter((t) => !t.hidden).map((t) => t.textContent);
assert.ok(titles[0]!.endsWith("for an hour of work"), titles[0]);
assert.equal(titles.join(" ").split("for an hour of work").length, 2, "once, beside the heading Jobs");
assert.equal(tile("y3"), undefined, "another crew's job isn't in the player's list");
const names = all(p, ".mix-tile .tile-name").map((n) => n.textContent);
assert.equal(names.filter((n) => n === "Dig").length, 1);
