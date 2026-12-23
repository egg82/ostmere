// Where the page asks for a drawing is where tools/scene/pieces/build.py writes it: OUT/<piece>/<state>.png, OUT being art/pieces.
import assert from "node:assert/strict";
import { servedArt } from "../../../src/reset/shell/art";

assert.equal(servedArt.figure("p7", "asleep_side"), "/assets/art/pieces/p7/asleep_side.png", "a pose is a state of the piece somebody is drawn as");
assert.equal(servedArt.piece("shed", "roofed"), "/assets/art/pieces/shed/roofed.png", "a thing is asked for the same way");
