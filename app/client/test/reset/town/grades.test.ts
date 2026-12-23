// Each light of a picture is today's: the filter on the drawing and the colour over it, from tools/scene/frame/grades.py.
// Also the word that each light is read out by.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { filterFor, lightWord } from "../../../src/reset/scene/picture";

const grades = readFileSync("../../tools/scene/frame/grades.py", "utf8");
const css = readFileSync("src/reset/css/scene.css", "utf8");
const rgba = String.raw`rgba\(\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)\s*\)`;
const numbers = (match: RegExpExecArray): number[] => match.slice(-4).map(Number);

function today(name: string): { filter: string; wash: number[] } {
  const found = new RegExp(String.raw`"${name}": \{"when": [^,]+, "filter": "([^"]+)",\s+"overlay": "${rgba}"`).exec(grades);
  assert.ok(found, `today's ${name} is found`);
  return { filter: found[1]!, wash: numbers(found) };
}

/** Ours, and today's name for it. `warm` is today's day and morning once the fire is lit. */
const LIGHTS = [["dark", "dark"], ["morning", "warm"], ["day", "warm"], ["dusk", "dusk"], ["night", "night"]] as const;

for (const [light, name] of LIGHTS) {
  assert.equal(filterFor(light), today(name).filter, `${light}: its filter is today's ${name}`);
  const wash = new RegExp(String.raw`\[data-light="${light}"\] > \.wash \{ background: ${rgba}; \}`).exec(css);
  assert.ok(wash, `${light} has a wash`);
  assert.deepEqual(numbers(wash), today(name).wash, `${light}: its wash is today's ${name}`);
}
assert.equal(lightWord("dark"), "night");
assert.equal(lightWord("dusk"), "dusk");
