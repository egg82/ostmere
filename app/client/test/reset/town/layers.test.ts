// What lies on the ground is drawn under all that stands on it, however low its foot is; light comes after both.
import assert from "node:assert/strict";
import { ordered } from "../../../src/reset/scene/layers";

const at = (name: string, y: number, layer?: "ground" | "ground_light" | "standing" | "cover" | "flame" | "light") => ({ name, y, layer });
const names = (things: { name: string }[]): string[] => things.map((t) => t.name);
assert.deepEqual(names(ordered([at("tent", 90, "standing"), at("someone", 70), at("frost", 448, "ground"), at("red", 276, "ground_light")])),
  ["frost", "red", "someone", "tent"], "the frost's foot is lowest, and it is still the first drawn");
assert.deepEqual(names(ordered([at("paths", 700, "ground"), at("frost", 448, "ground")])), ["paths", "frost"], "what lies flat lies as it came");
assert.deepEqual(names(ordered([at("fire", 1, "flame"), at("fog", 832, "cover"), at("low", 850)])), ["low", "fog", "fire"], "what lies over the whole picture is over all that stands, and under what burns");
assert.deepEqual(names(ordered([at("glow", 10, "light"), at("fire", 1, "flame"), at("tent", 90, "standing"), at("someone", 300)])), ["tent", "someone", "fire", "glow"], "what burns is over them, and light over all");
