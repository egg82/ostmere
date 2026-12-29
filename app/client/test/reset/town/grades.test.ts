// Each light of a picture is today's: the filter on the drawing and the colour over it, from tools/scene/frame/grades.py,
// and so are the seconds it takes to come. Also the word that each light is read out by.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { filterFor, lightWord } from "../../../src/reset/scene/picture";
import { GRADE_S } from "../../../src/scene/manifest";

const grades = readFileSync("../../tools/scene/frame/grades.py", "utf8");
const css = readFileSync("src/reset/css/scene/picture.css", "utf8");
const rgba = String.raw`rgba\(\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)\s*\)`;
const numbers = (match: RegExpExecArray): number[] => match.slice(-4).map(Number);

function today(name: string): { filter: string; wash: number[]; seconds: number } {
  const found = new RegExp(String.raw`"${name}": \{"when": [^,]+, "filter": "([^"]+)",\s+"overlay": "${rgba}"(?:, "ease_s": (?<ease>\d+))?`).exec(grades);
  assert.ok(found, `today's ${name} is found`);
  return { filter: found[1]!, wash: found.slice(2, 6).map(Number), seconds: Number(found.groups!.ease ?? GRADE_S) };
}

/** The seconds both the filter and the wash take where a light says none of its own. */
function usual(): number {
  const found = [...css.matchAll(/\.picture\.eases > \.[\w-]+ \{ transition: (?:filter|background-color) var\(--ease, ([\d.]+)s\) linear; \}/g)].map((m) => Number(m[1]));
  assert.equal(found.length, 2, "the drawing and the wash both ease");
  assert.equal(found[0], found[1], "and together");
  return found[0]!;
}

/** Ours, and today's name for it. `warm` is today's day and morning once the fire is lit. */
const LIGHTS = [["dark", "dark"], ["cold", "cold"], ["morning", "warm"], ["day", "warm"], ["dusk", "dusk"], ["night", "night"]] as const;

for (const [light, name] of LIGHTS) {
  assert.equal(filterFor(light), today(name).filter, `${light}: its filter is today's ${name}`);
  const wash = new RegExp(String.raw`\[data-light="${light}"\] > \.wash \{ background: ${rgba}; \}`).exec(css);
  assert.ok(wash, `${light} has a wash`);
  assert.deepEqual(numbers(wash), today(name).wash, `${light}: its wash is today's ${name}`);
  const own = new RegExp(String.raw`\.picture\[data-light="${light}"\] \{ --ease: ([\d.]+)s; \}`).exec(css);
  assert.equal(own ? Number(own[1]) : usual(), today(name).seconds, `${light}: it comes on in the seconds today's ${name} does`);
}
assert.ok(/:where\(\[data-motion="off"\]\) \.picture\.eases > \.picture-drawn, :where\(\[data-motion="off"\]\) \.picture\.eases > \.wash \{ transition: none; \}/.test(css), "no light comes on where no motion is asked for");
assert.equal(lightWord("dark"), "night");
assert.equal(lightWord("cold"), "day", "the cold before the fire is by day");
assert.equal(lightWord("dusk"), "dusk");
