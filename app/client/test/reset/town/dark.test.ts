// The dark that the opening wakes in: darker than the night and drawn as today's, and read out by a word that there is.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { filterFor, lightWord } from "../../../src/reset/scene/picture";

const today = /"dark": \{"when": None, "filter": "([^"]+)",\s+"overlay": "rgba\((\d+),(\d+),(\d+),([\d.]+)\)"/.exec(readFileSync("../../tools/scene/frame/grades.py", "utf8"));
assert.ok(today, "today's dark is found");
assert.equal(filterFor("dark"), today[1]);
const css = readFileSync("src/reset/css/scene.css", "utf8");
assert.ok(css.includes(`[data-light="dark"] > .wash { background: rgba(${today.slice(2, 5).join(", ")}, ${today[5]!.replace(/^0/, "")}); }`), "its wash is today's");
assert.ok(filterFor("night") !== filterFor("dark"));
assert.equal(lightWord("dark"), "night");
assert.equal(lightWord("dusk"), "dusk");
