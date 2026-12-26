// A card's upside stands under its name, the number a need has of it stands out, and a row that can't start only opens (SC23).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { stands } from "../../../src/reset/shell/turn/unchanged";
import type { FakeEl } from "../../fake-dom";
import { page, payload, type Page } from "../page";

type Card = Wire["Card"];
const shown = payload<Wire["Shown"]>("thirty_cards");

async function row(change: Partial<Card>, phone = false): Promise<{ p: Page; node: () => FakeEl }> {
  const made = structuredClone(shown);
  Object.assign(made.view.cards.find((x) => x.card === "c01")!, { changes: [], ...change });
  const p = await page(["thirty_cards"], (server) => {
    server.open = () => Promise.resolve(made);
    Object.assign(window, { matchMedia: () => ({ matches: phone, addEventListener: () => undefined }) });
  });
  return { p, node: () => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")! };
}

let c = await row({ upside: "Warmer nights.", gives: [] });   // one that gives to no store: hourrow.test.ts has the other
const under = c.node().querySelector(".card-upside")!;
assert.deepEqual([under.textContent, under.hidden], ["Warmer nights.", false]);
assert.equal(c.node().querySelector(".sheet-upside")!.textContent, "Warmer nights.", "the sheet has the whole of a cut line");
c = await row({ upside: null });
assert.equal(c.node().querySelector(".card-upside")!.hidden, true);

// the two halves as sent, not the whole line
c = await row({ matters: "need", unmet_need: "Ladder level 3 · have 1", unmet_halves: { asked: "Ladder level 3", have: 1 }, blocked: null });
assert.deepEqual(c.node().querySelectorAll(".card-needs .need-have").map((n) => [n.textContent, n.parent!.textContent]).filter(([, t]) => t!.startsWith("Ladder")), [["1", "Ladder level 3 · have 1"]]);
const block = { reason: null, unmet: ["Stairs 2 · have 0"], halves: [{ asked: "Stairs 2", have: 0 }], short: [], waits_for: [], unfelt: null };
c = await row({ blocked: block, unmet_need: null, unmet_halves: null });
assert.ok(c.node().querySelectorAll(".card-need.step").some((n) => n.querySelector(".need-have")?.textContent === "0" && n.textContent === "Stairs 2 · have 0"));

// a figure in the line that changes is a change to what a press acted on
const then = structuredClone(shown.view), now = structuredClone(shown.view);
const send = { kind: "send" as const, card: "c01", person_ids: [] as string[] };
assert.equal(stands(send, then, now), true, "control");
now.cards.find((x) => x.card === "c01")!.upside = "Warmer nights by 2.";
assert.equal(stands(send, then, now), false);

// short of something, busy or waiting on a need: at either size a press opens the card, and asks for nothing
const none = { reason: null, unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
for (const change of [{ unmet_need: "Ladder level 3 · have 1", blocked: null }, { blocked: none }, { blocked: { ...none, unmet: ["Stairs 2 · have 0"] } }]) {
  for (const phone of [false, true]) {
    c = await row({ ...change, settings: [], most: 0, one_tap: null, queue_as: null }, phone);
    const tap = c.node().querySelector(".card-tap")!;
    assert.equal(tap.getAttribute("aria-disabled"), null, JSON.stringify(change));
    tap.click();
    assert.equal(c.node().querySelector(".card-more")!.getAttribute("aria-expanded"), "true");
    assert.deepEqual(c.p.server.asked, []);
    assert.equal(c.node().classList.contains("tap-failed"), false);
  }
}

// the fake DOM lays nothing out: what only a layout shows is held to its rule in the stylesheet, and measured in a browser
const css = readFileSync("src/reset/css/work.css", "utf8");
assert.ok(css.includes('@media (max-width: 63.99rem) and (orientation: portrait) {'));

// "When ready" stands on the row at both sizes; a phone's row has no room for a place's name, which its sheet has
for (const phone of [false, true]) {
  c = await row({ queue_as: "tap", may_queue: true, opens_at: shown.view.at + 60, at_place: shown.view.cards.find((x) => x.at_place)!.at_place }, phone);
  const button = c.node().querySelector(".card-queue")!;
  assert.deepEqual([button.hidden, button.parent!.classList.contains("work-card")], [false, true]);
}
assert.ok(/^ {2}\.work-card > \.card-place \{ display: none; \}/m.test(css));
// at large text it goes under the row, which else has too few letters to a line for the job's name
const narrow = css.slice(css.indexOf("@container (max-width: 17em) {")).split("\n}")[0]!;
assert.ok(narrow.includes(".work-card > .card-queue { grid-area: 2 / 1 / 3 / 3;"), narrow);

// a card under way that a mix feeds says beside its time left how many hours of work a day go into it (SC24)
const rests = async (hours: number | null): Promise<string[]> => {
  const r = await row({ ready_at: shown.view.at + 7200, work_a_day: hours === null ? null : hours * 3600 });
  r.node().querySelector(".card-more")!.click();
  return r.p.root.querySelectorAll(".who-when .when").map((n) => n.textContent);
};
const [bare] = await rests(null);
assert.ok(bare && !bare.includes("a day"), bare);
assert.equal((await rests(14))[0], `${bare} at 14 hours of work a day`);
assert.equal((await rests(1))[0], `${bare} at 1 hour of work a day`);
