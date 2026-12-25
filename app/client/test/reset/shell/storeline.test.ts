// A full store says so by its numbers (SC46): no time until full, and one that nothing changes is its name and its numbers. Where the stores stand beside the
// editor it has only those the edit changes, and Add goes while what could be added is listed.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent } from "../../fake-dom";
import { page, payload, wait } from "../page";

let wide = true;
const shown = structuredClone(payload<Wire["Shown"]>("mixes/small"));
const full = shown.view.stores.find((s) => s.now && s.rated)!;
Object.assign(full, { cap: full.now!.value, went_out: [] });
Object.assign(full.now!, { rate: 0, limit: full.cap });
shown.view.days[0]!.doing = "";
const mix = shown.view.mixes.find((m) => m.mix === shown.view.days[0]!.active)!;
mix.parts = mix.parts.slice(0, 1);
const up = async (shown: Wire["Shown"]): ReturnType<typeof page> => {
  const p = await page(["mixes/small"], (server) => {
    server.open = () => Promise.resolve(shown);
    Object.assign(window, { matchMedia: () => ({ get matches() { return wide; }, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
  });
  p.root.querySelector(".th-edit, .th-foot .tq-side")!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
  await wait(200);
  return p;
};

const row = (p: Awaited<ReturnType<typeof page>>) => p.root.querySelector(`.low .store-row[data-store="${full.store}"]`)!;
// the time it was to be full by has not been asked for again yet
assert.ok(full.fills_at !== null && full.sources.length > 0);
let p = await up(shown);
assert.equal(row(p).querySelector(".store-lasts")!.textContent, "", "a full store says no time until it is full");

const still = structuredClone(shown);
Object.assign(still.view.stores.find((s) => s.store === full.store)!, { sources: [], fills_at: null });
p = await up(still);
assert.equal(row(p).querySelector("button"), null);
assert.equal(row(p).textContent, `${full.name}${full.cap! / 3600000} / ${full.cap! / 3600000}`);
assert.equal(p.root.querySelectorAll(".effect-store").length, p.root.querySelectorAll(".effect-store.changed").length);
const add = (): boolean => p.root.querySelectorAll(".mix-tools button").find((b) => b.textContent === "Add")!.hidden;
assert.ok(p.root.querySelector(".mix-tile"), "what could be added is listed");
assert.equal(add(), true);

wide = false;
p = await up(shown);
assert.ok(p.root.querySelectorAll(".effect-store").some((r) => !r.classList.contains("changed")), "a phone keeps them all");

const css = readFileSync("src/reset/css/mixes.css", "utf8");
assert.ok(css.includes(".game:has(.mix-page) :is(.goal-bar, .coming-line, .felt, .camp-bar, .strip, .low-line, .head-tiles, .head-panel, .tabs, .foot, .th-foot, .trail-bar) { display: none; }"), "a phone's editor has the screen");
