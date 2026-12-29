// The ash falls one drawn pixel at a time (src/reset/css/scene/picture.css): it is pixel art, and a picture between two of its pixels costs as
// much as one that shows. Each step falls clear of the clock's beat (src/reset/motion/beat.ts), or a timer's jitter would decide
// which beat shows it.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { BEAT_HZ } from "../../../src/reset/motion/beat";

const css = readFileSync("src/reset/css/scene/picture.css", "utf8");
const [, seconds, steps, delay] = css.match(/animation: ash-falls (\d+)s steps\((\d+)\) (-\d+)ms infinite paused/) ?? [];
assert.ok(steps, "the ash falls in steps");
assert.equal(Number(steps), Number(css.match(/@keyframes ash-falls \{ to \{ transform: translateY\((\d+)px\)/)?.[1]), "a step is one drawn pixel");

const beat = 1000 / BEAT_HZ, step = Number(seconds) * 1000 / Number(steps);
const margins = Array.from({ length: Number(steps) }, (_, n) => {
  const past = ((n + 1) * step + Number(delay)) % beat;
  return Math.min(past, beat - past);
});
assert.ok(Math.min(...margins) > 10, `each step is ${Math.min(...margins)} ms or more from a beat`);
