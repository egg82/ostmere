// The page's own words are the sheets', every scene payload has them, and the main controls are a thumb tall.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import { WORDS, wordIn } from "../../src/reset/shell/words";
import { payload } from "./page";

const SHEETS = "../../content/reset/sheets";
const rows = readdirSync(SHEETS).filter((f) => f.startsWith("ui-words-")).flatMap((f) => readFileSync(`${SHEETS}/${f}`, "utf8").trim().split("\n"))
  .map((r) => JSON.parse(r) as { id: string; text: string });
assert.ok(rows.length > 300);
assert.deepEqual(WORDS.filter((w) => !rows.some((r) => r.id === w)), []);
const { view } = payload<Wire["Shown"]>("scene_taps");
for (const w of WORDS) assert.ok(rows.some((r) => r.id === w && r.text === view.own_words.find((o) => o.word === w)?.text), w);
assert.equal(wordIn(view, "gained", { n: "2", item: "ropes" }), "Into the stores: 2 ropes");
assert.throws(() => wordIn(view, "gained", { n: "2" }), /item/);
assert.throws(() => wordIn({ ...view, own_words: [] }, "next"), /next/);

const css = readFileSync("src/reset/css/shell.css", "utf8");
const tall = /\.main-button, \.quiet-button \{ min-height: ([\d.]+)rem/.exec(css);
assert.ok(tall && Number(tall[1]) * 16 >= 44, "the main controls are under 44 px");
