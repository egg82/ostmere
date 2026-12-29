// One place asks the device for less motion (SC68): src/prefs/page.ts, which puts the answer on the root. A stylesheet
// or a part of the page that asked for itself would not hear the player's pick.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";

const ASKS = "prefers-reduced-motion";
const ONE = "src/prefs/page.ts";
const under = (dir: string): string[] => readdirSync(dir).flatMap((f) => (f.includes(".") ? [`${dir}/${f}`] : under(`${dir}/${f}`)));
const asking = (files: readonly (readonly [string, string])[]): string[] => files.filter(([path, text]) => path !== ONE && text.includes(ASKS)).map(([path]) => path);

const files = [...under("src"), ...under("../ashfall_app/static")].filter((f) => /\.(css|ts|html)$/.test(f)).map((f) => [f, readFileSync(f, "utf8")] as const);
for (const seen of ["src/reset/css/talk.css", "src/ui/dom.ts", "../ashfall_app/static/index.html", ONE]) assert.ok(files.some(([path]) => path === seen), `the gate doesn't read ${seen}`);
assert.deepEqual(asking([["src/planted.css", `@media (${ASKS}: reduce) { .x { animation: none; } }`]]), ["src/planted.css"], "a planted query passes");
assert.deepEqual(asking(files), [], `only ${ONE} asks; a rule answers to :where([data-motion="off"])`);
