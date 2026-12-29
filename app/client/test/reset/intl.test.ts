// The page writes in the language of its words: every Intl formatter in src/reset asks for `en` by name, never the browser's.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";

const CALL = /\b(?:Intl\.\w+|toLocale\w*String|toLocale\w+Case)\s*\((?!\s*"en")|\blocaleCompare\s*\((?![^()]*,\s*"en")/g;
const unnamed = (code: string): string[] => code.match(CALL) ?? [];

for (const bad of ['new Intl.ListFormat()', "new Intl.NumberFormat(undefined, o)", "Intl.DateTimeFormat(navigator.language)", "n.toLocaleString()", "a.localeCompare(b)"]) {
  assert.equal(unnamed(bad).length, 1, bad);
}
for (const good of ['new Intl.ListFormat("en")', 'n.toLocaleString("en")', 'a.localeCompare(b, "en")']) assert.deepEqual(unnamed(good), [], good);

const walk = (dir: string): string[] => readdirSync(dir).flatMap((f) => (f.includes(".") ? [`${dir}/${f}`] : walk(`${dir}/${f}`)));
const files = walk("src/reset").filter((f) => f.endsWith(".ts"));
assert.ok(files.length > 20);
assert.ok(files.some((f) => readFileSync(f, "utf8").includes('new Intl.ListFormat("en")')), "the scan reads no formatter");
assert.deepEqual(files.flatMap((f) => unnamed(readFileSync(f, "utf8")).map((call) => `${f}: ${call}`)), []);
