// A store is one line (SC46): one that nothing moves says full or empty where its rate would be. Beside the editor's rows stands no
// store that isn't falling or changed, and what could be added is listed once "Add job" is pressed.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent } from "../../fake-dom";
import { page, payload, wait } from "../page";

const shown = structuredClone(payload<Wire["Shown"]>("mixes/small"));
const full = shown.view.stores.find((s) => s.now && s.rated)!;
Object.assign(full, { cap: full.now!.value, went_out: [] });
Object.assign(full.now!, { rate: 0, limit: full.cap });
shown.view.days[0]!.doing = "";
const mix = shown.view.mixes.find((m) => m.mix === shown.view.days[0]!.active)!;
mix.parts = mix.parts.slice(0, 1);
const up = async (): ReturnType<typeof page> => {
  const p = await page(["mixes/small"], (server) => {
    server.open = () => Promise.resolve(shown);
    Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
  });
  p.root.querySelector(".th-edit, .th-foot .tq-side")!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
  await wait(200);
  return p;
};

const p = await up();
const row = p.root.querySelector(`.low .store-row[data-store="${full.store}"]`)!;
assert.ok(row.querySelector(".store-rate")!.textContent.startsWith("full"), "the word stands where the rate would");
assert.ok(row.querySelector(".rate-words")!.classList.contains("full"), "with its mark");
assert.equal(row.querySelector(".store-lasts")!.textContent, "", "and is said once");
// the full store moves in nobody's hands now: no line of its own past the rows, and nothing behind "Stores (n)"
assert.ok(!p.root.querySelectorAll(".mt.plain").some((r) => r.textContent.startsWith(full.name)));
assert.equal(p.root.querySelector(".mt-stores")!.hidden, true);
const tiles = (): boolean => p.root.querySelector(".mt-offer")!.hidden;
assert.equal(tiles(), true);
p.root.querySelector(".mt-add")!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
assert.deepEqual([tiles(), p.root.querySelector(".mt-add")!.getAttribute("aria-expanded")], [false, "true"]);
assert.ok(p.root.querySelector(".mix-tile"));

const css = readFileSync("src/reset/css/mixes.css", "utf8");
assert.ok(css.includes(".game:has(.mix-page) :is(.goal-bar, .coming-line, .felt, .camp-bar, .strip, .low-line, .head-tiles, .head-panel, .tabs, .foot, .th-foot, .trail-bar) { display: none; }"), "a phone's editor has the screen");
