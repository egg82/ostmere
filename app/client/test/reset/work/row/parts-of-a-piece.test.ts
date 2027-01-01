// Every take and make of a part of a piece that the sheets have, on the tile and in the opened card (SC23): what the store
// holds and what it is after, in whole ones, and short only where it is.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../../src/api/reset";
import { filesIn, openSheetOf, page, payload } from "../../page";

const ITEM = 3_600_000, SHEETS = "../../content/reset/sheets", CAP = 100;
type Flow = { what: string; amount: number | string };
type Play = { id: string; takes?: Flow[]; makes?: Flow[] };
const of = (a: Flow["amount"]): number => { const [n, d] = String(a).split("/"); return Number(n) / Number(d ?? 1); };
const parts = filesIn(SHEETS, "play.jsonl").flatMap((file) => {
  const rows = readFileSync(`${SHEETS}/${file}`, "utf8").split("\n").filter(Boolean).map((r) => JSON.parse(r) as Play);
  return rows.flatMap((c) => (["takes", "makes"] as const).flatMap((way) => (c[way] ?? []).filter((f) => !Number.isInteger(of(f.amount)))
    .map((f) => ({ card: `${file.split("/")[0]}/${c.id}`, way, what: f.what, amount: of(f.amount) }))));
});
assert.ok(parts.some((p) => p.card === "i-1/cook_pot" && p.way === "takes"), "the sweep reads the sheets");
const cases = parts.flatMap((p, i) => [4, 4.5, 0.5, 0.2].map((held, j) => ({ ...p, held, id: `p${i}-${j}` })));

const made = structuredClone(payload<Wire["Shown"]>("thirty_cards"));
const like = made.view.cards.find((c) => c.card === "c01")!;
made.view.cards = cases.map((c): Wire["Card"] => ({
  ...like, card: c.id, name: c.id, changes: [], stages: [], stage: 0, blocked: null,
  price: c.way === "takes" ? [{ store: c.id, name: c.what, one: null, need_units: Math.round(c.amount * ITEM), have_units: c.held * ITEM, laid_units: 0, gathering: null }] : [],
  gives: c.way === "makes" ? [{ id: c.id, name: c.what }] : [],
  makes: c.way === "makes" ? [{ store: c.id, units: Math.round(c.amount * ITEM) } as Wire["Card"]["makes"][number]] : [],
}));
made.view.stores = cases.map((c): Wire["View"]["stores"][number] => ({
  ...made.view.stores[0]!, store: c.id, name: c.what, cap: CAP * ITEM, fills_at: null, sources: [],
  now: { since: made.view.at, value: c.held * ITEM, rate: 0, limit: null },
}));
const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });

const moved = (was: number, then: number): string => (was === then ? `${then}` : `now ${was} →  after ${then}`);
const wrong: string[] = [];
for (const c of cases) {
  const short = c.way === "takes" && c.held < c.amount, is = Math.floor(c.held);
  const n = c.way === "makes" ? `${moved(is, Math.floor(c.held + c.amount))} / ${CAP}`
    : short ? `${is} / ${Math.ceil(c.amount)}` : moved(is, Math.floor(c.held - c.amount));
  const head = p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === c.id)!;
  const tile = head.closest(".work-card")!.querySelector(c.way === "takes" ? ".card-need" : ".card-give")!;
  head.click();
  const row = openSheetOf(p).querySelector(".price-n")!;
  const got = [tile.textContent, tile.classList.contains("short"), row.textContent, row.closest(".price-row")!.classList.contains("short")];
  head.click();
  const want = [`${c.what} ${n}`, short, n, short];
  if (JSON.stringify(got) !== JSON.stringify(want)) wrong.push(`${c.card} ${c.way} ${c.what}, ${c.held} held: ${JSON.stringify(got)} for ${JSON.stringify(want)}`);
}
assert.deepEqual(wrong, []);
