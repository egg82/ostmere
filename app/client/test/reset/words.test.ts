// The page's own words are the sheets', every scene payload has them, and the main controls are a thumb tall.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import { WORDS, wordIn } from "../../src/reset/shell/words";
import { payload } from "./page";

const SHEETS = "../../content/reset/sheets";
type Row = { id: string; kind: string; text: string; plural?: string; link_words?: string; link?: string };
const read = (file: string): Row[] => readFileSync(file, "utf8").trim().split("\n").filter(Boolean).map((r) => JSON.parse(r) as Row);
// the opening's own sheet first: the page has a few words of its own there
const rows = ["i-0/ui-words.jsonl", ...readdirSync(SHEETS).filter((f) => f.startsWith("ui-words-"))].flatMap((f) => read(`${SHEETS}/${f}`));
// words whose sheet rows are still on their way: a row that has arrived says the same
const coming = read("../tests/api/reset/coming_words.jsonl");
assert.deepEqual(coming.filter((c) => rows.some((r) => r.id === c.id && r.kind === c.kind && r.text !== c.text)), []);
assert.ok(rows.length > 300);
const text = new Map([...rows, ...coming].flatMap((r): [string, string][] => [[r.kind === "heading" || r.kind === "wait" ? `${r.kind}/${r.id}` : r.id, r.text], ...(r.plural ? [[`many/${r.id}`, r.plural] as [string, string]] : []), ...(r.link_words && r.link ? [[`link_words/${r.id}`, r.link_words], [`link/${r.id}`, r.link]] as [string, string][] : [])]));
assert.deepEqual(WORDS.filter((w) => !text.has(w)), []);
const { view } = payload<Wire["Shown"]>("scene_taps");
for (const w of WORDS) assert.equal(view.own_words.find((o) => o.word === w)?.text, text.get(w), w);
assert.equal(wordIn(view, "gained", { n: "2", item: "ropes" }), "Into the stores: 2 ropes");
assert.throws(() => wordIn(view, "gained", { n: "2" }), /item/);
assert.throws(() => wordIn({ ...view, own_words: [] }, "next"), /next/);

const css = readFileSync("src/reset/css/shell.css", "utf8");
const tall = /\.main-button, \.quiet-button \{ min-height: ([\d.]+)rem/.exec(css);
assert.ok(tall && Number(tall[1]) * 16 >= 44, "the main controls are under 44 px");
