// A page at rest moves only when a picture changes (src/reset/motion/): an animation the browser runs by itself is composed at every
// refresh of the screen, for as long as it lasts. So each long one in the stylesheet stands `paused` for the clock to move, and this names
// them all: one more is added here by whoever adds it. What isn't named is over in LONGEST_S.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { filesIn } from "../page";

const LONGEST_S = 1;
const LONG = ["ash-falls", "card-fill", "noted", "point"];
const dir = "src/reset/css";
const css = filesIn(dir, ".css").map((f) => readFileSync(`${dir}/${f}`, "utf8").replace(/\/\*[\s\S]*?\*\//g, "")).join("\n");

const named = [...css.matchAll(/@keyframes\s+([\w-]+)/g)].map((m) => m[1]!);
const said = [...css.matchAll(/[;{\s]animation:\s*([^;}]+)/g)].map((m) => m[1]!.trim()).filter((a) => a !== "none");
assert.ok(said.length > 10, "the stylesheet's animations were read");

/** Its name, and whether it lasts: without end, or for longer than a moment, or for as long as a job says. */
const read = (one: string): { name: string | undefined; lasts: boolean } => {
  const words = one.split(/\s+/), time = words.find((w) => /^[\d.]+m?s$/.test(w));
  const seconds = time === undefined ? Infinity : parseFloat(time) / (time.endsWith("ms") ? 1000 : 1);
  return { name: words.find((w) => named.includes(w)), lasts: words.includes("infinite") || seconds > LONGEST_S };
};
for (const one of said) {
  const { name, lasts } = read(one);
  assert.ok(name, `it names its keyframes: ${one}`);
  assert.equal(lasts, LONG.includes(name), `${name} is named here if it lasts, and only then`);
  if (lasts) assert.ok(one.split(/\s+/).includes("paused"), `the clock moves ${name}, not the browser: ${one}`);
}
assert.deepEqual([...new Set(said.map((one) => read(one).name!).filter((n) => LONG.includes(n)))].sort(), LONG, "each one named is still there");
assert.ok(!/animation-play-state/.test(css), "and nothing sets one going again");
