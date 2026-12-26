// A store that the town has never held is drawn by its name and its number wherever a job that makes it is, and leads nowhere: the
// Stores page has no row of it (SC80).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import type { FakeEl } from "../../../fake-dom";
import { all, press, rows } from "../../mixes/editor/helpers";
import { changed, choose, openSheetOf, page, payload, wait, type Page } from "../../page";

const ITEM = 3_600_000;
const view = payload<Wire["Shown"]>("largest_mix").view;
const job = "c00", mine = view.days[0]!.running;
const made = (units: number): Wire["Amount"] => ({ store: "moss", name: "blue moss", one: null, units: units * ITEM });
assert.ok(!view.stores.some((s) => s.store === "moss"), "the town has never held it");

const with_ = async (more: Partial<Wire["Card"]>, day: (v: Wire["View"]) => Wire["View"] = (v) => v): Promise<Page> => {
  const change = (v: Wire["View"]): Wire["View"] => day({
    ...v, mixes: v.mixes.map((m) => (m.mix === mine ? { ...m, parts: [{ kind: "card", card: job, share: 5000, name: "the job", finished: false }] } : m)),
    cards: v.cards.map((c) => (c.card === job ? { ...c, gives: [{ id: "moss", name: "blue moss" }], makes: [made(4)], hour: null, round_hour: null, ...more } : c)) });
  const p = await page(["largest_mix"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), change); });
  await wait(5);
  return p;
};
const says = (text: string, like: RegExp): void => { assert.ok(like.test(text), `${like} is not in: ${text}`); };
const hour = { price: [], makes: [made(2)] }, byHour = { hour, makes: [] };
const head = (p: Page): FakeEl => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === job)!;
const gives = (p: Page): string => head(p).closest(".work-card")!.querySelector(".card-gives")!.textContent;

// the closed card: what a round puts there, on top of none, or what an hour of it does
let p = await with_({});
says(gives(p), /blue moss.*0.*4/);
says(gives(await with_(byHour)), /blue moss.*\+2 an hour/);

// the opened card: a row like any other, whose name is no link
p = await with_({});
head(p).click();
const name = openSheetOf(p).querySelectorAll(".price-name").find((n) => n.textContent === "blue moss")!;
assert.ok(name, "the opened card has its row");
assert.equal(name.querySelector("button"), null);
says(name.parent!.querySelector(".price-n")!.textContent, /0.*4/);

// a row of the mix
p = await with_(byHour);
press(p.root.querySelector(".th-edit")!);
says(rows(p).map((r) => r.textContent).join("|"), /blue moss.*\+2 an hour/);

// a line of somebody else's day
const ann = (v: Wire["View"]): Wire["View"] => ({ ...v, days: [v.days[0]!, { ...v.days[0]!, owner: "ann", name: "Ann", is_crew: false, active: mine!, running: mine!, job: null,
  rules: [], holding: [], passed: [], and_waits: [], rule_on: null, claims: [], job_parts: [{ card: "c01", share: 4000 }] }] });
p = await with_(byHour, (v) => ann({ ...v, cards: v.cards.map((c) => (c.card === "c01" ? { ...c, gives: [{ id: "moss", name: "blue moss" }], makes: [], hour, round_hour: null } : c)) }));
press(p.root.querySelector(".th-edit")!);
await wait(200);
choose(p, ".mix-head .head-pick", "ann");
await wait(200);
const line = all(p, ".mix-rows .mt-part").map((n) => n.textContent).join("|");
says(line, /blue moss/);
says(line, /\+2 an hour/);
