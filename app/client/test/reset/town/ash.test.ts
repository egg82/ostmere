// The ash in the air: over each part that the wire names, one pattern through them all, and gone with the field.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fixtureArt } from "../../../fixtures/reset-art";
import { Pictured } from "../../../src/reset/scene/picture";
import { fakeDocument, install, type FakeEl } from "../../fake-dom";
import { payload } from "../page";

install();
const seen = payload<Wire["Shown"]>("forty_people").view.picture!;
const pictured = new Pictured(fixtureArt);
document.body.append(pictured.node);
const boxes = (): FakeEl[] => fakeDocument.body.querySelectorAll(".ash");
const styles = (box: FakeEl): (string | undefined)[] => ["left", "top", "width", "height"].map((k) => box.style[k]);

pictured.draw(seen, null);
assert.deepEqual(boxes().map(styles), [["0px", "0px", "960px", "832px"]]);

pictured.draw({ ...seen, ash: [{ x0: 0, y0: 0, x1: 226, y1: 60 }, { x0: 226, y0: 236, x1: 480, y1: 288 }] }, null);
assert.deepEqual(boxes().map(styles), [["0px", "0px", "226px", "60px"], ["226px", "236px", "254px", "52px"]]);
const falling = boxes()[1]!.querySelector(".ash-falling")!;
assert.ok(falling.style["backgroundImage"]!.startsWith('url("'));
assert.equal(falling.style["backgroundPosition"], "-226px -236px", "a speck that crosses from one part to the next goes on");

const same = boxes()[0];
pictured.draw({ ...seen, ash: [{ x0: 0, y0: 0, x1: 226, y1: 60 }, { x0: 226, y0: 236, x1: 480, y1: 288 }] }, null);
assert.equal(boxes()[0], same, "drawn again, it goes on falling from where it was");

pictured.draw({ ...seen, ash: [] }, null);
assert.equal(boxes().length, 0);
