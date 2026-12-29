// Text size (SC70): the settings' size stands on the root's, so whatever is sized in rem grows with it. A size in px
// would not, and a picture sized in rem would.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { choose } from "../../src/prefs/choices";
import { apply } from "../../src/prefs/page";

const under = (dir: string): string[] => readdirSync(dir).flatMap((f) => (f.includes(".") ? [`${dir}/${f}`] : under(`${dir}/${f}`)));
const sheets = under("src").filter((f) => f.endsWith(".css")).map((f) => [f, readFileSync(f, "utf8")] as const);
const fixed = (text: string): string[] => [...text.matchAll(/(?<![-\w])font(?:-size)?: [^;{}]*/g)].map((m) => m[0]).filter((d) => /\dpx/.test(d) && !d.includes("var(--ts, 1)"));

assert.deepEqual(fixed(".a { font-size: 12px; } .b { font: 400 15px/1.4 serif; }").length, 2, "a planted px size passes");
assert.ok(sheets.some(([f]) => f === "src/css/tokens.css"), "the test doesn't read the root's sheet");
assert.deepEqual(sheets.flatMap(([f, text]) => fixed(text).map((d) => `${f}: ${d}`)), [], "text that wouldn't grow");
assert.ok(/^html \{ font-size: calc\(clamp\([^;]*\) \* var\(--ts, 1\)\); \}/m.test(readFileSync("src/css/tokens.css", "utf8")), "the root doesn't take the size");

// one side a face, which its box and its letter's cap both read (.face, scene.css)
const rules = sheets.flatMap(([, text]) => [...text.matchAll(/\.face \{[^}]*\}/g)].map((m) => m[0]));
const faces = rules.flatMap((r) => [...r.matchAll(/--side: ([^;]*);/g)].map((m) => m[1]!));
assert.ok(faces.length >= 7, `only ${faces.length} face sizes read`);
assert.deepEqual(rules.flatMap((r) => [...r.matchAll(/(?<![-\w])(?:width|height): [^;}]*/g)].map((m) => m[0])), ["width: var(--side)", "height: var(--side)"], "a face sized past its side");
assert.deepEqual(faces.filter((v) => /\d(r?em)\b/.test(v) && !v.includes("/ var(--ts, 1)")), [], "a face grows with the text");

// the three sizes' buttons keep one box while the size changes under the finger: their height and their edge are px
const foot = readFileSync("src/reset/css/foot.css", "utf8");
assert.ok(/^\.sm-size \.sm-unit \{[^}]*min-height: calc\(2\.75rem \/ var\(--ts, 1\)\)/m.test(foot), "a size's button grows taller as it is pressed");
// all three strips of the Reading row, so that they end on one edge
assert.ok(/^\.sm-reading \.sm-two \{ margin-right: calc\(1\.1rem \/ var\(--ts, 1\) - 1\.1rem\); \}/m.test(foot), "the sizes move sideways with the sheet's padding, or end past the two under them");

const held = new Map<string, string>(), set = new Map<string, string>(), dataset: Record<string, string> = {};
Object.assign(globalThis, {
  localStorage: { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } },
  document: { documentElement: { dataset, style: { setProperty: (k: string, v: string) => { set.set(k, v); } } } },
  window: {},
});
apply();
assert.equal(set.get("--ts"), "1");
choose("size", 1.4);
apply();
assert.equal(set.get("--ts"), "1.4");
delete dataset["motion"];   // the stand-ins stay for the files after this one
