// A light goes on coming while the Town is shut: opened after so many seconds, the picture stands where the light has got to and
// goes on from there, by the seconds the page first heard of it (css/scene/picture.css has how long each takes).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload } from "../page";

type Light = Wire["Picture"]["light"];
const shown = payload<Wire["Shown"]>("forty_people");
const lit = (light: Light): Wire["Shown"] => ({ ...shown, view: { ...shown.view, picture: { ...shown.view.picture!, light } } });

let ms = 1_000;
const p = await page(["forty_people"], () => undefined, () => ms);
const tab = (id: string): void => { p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === id)!.click(); };
const drawing = (): FakeEl => p.root.querySelector(".looking .picture-drawn")!;
const wash = (): FakeEl => p.root.querySelector(".looking .wash")!;
const delays = (): (string | undefined)[] => [drawing().style["transitionDelay"], wash().style["transitionDelay"]];
/** What the picture was when the page last made the browser take it in: what it comes on from. */
let from: string[] = [];
const watch = (): void => {
  const node = p.root.querySelector(".looking .picture")!;
  Object.defineProperty(node, "offsetWidth", { configurable: true, get: () => { from.push(node.dataset["light"]!); return 0; } });
};
const open = (): string => { from = []; tab("town"); return p.root.querySelector(".looking .picture")!.dataset["light"]!; };

// the first light a page hears of is there at once, as after a reload
tab("town");
watch();
assert.deepEqual(delays().map((d) => d ?? ""), ["", ""]);

tab("work");
p.held.take(lit("dusk"));
ms += 20_000;
assert.equal(open(), "dusk");
assert.deepEqual(delays(), ["-20s", "-20s"], "20 s of dusk have gone by");
assert.deepEqual(from, ["day"], "and it comes on from the day");

// drawn anew, it stands where it has got to: nothing starts again
ms += 5_000;
from = [];
p.held.take(lit("dusk"));
assert.deepEqual(delays(), ["-25s", "-25s"]);

// the same for any light, the quick ones too: after its seconds the delay is past them, and the light is simply there
tab("work");
p.held.take(lit("night"));
ms += 60_000;
assert.equal(open(), "night");
assert.deepEqual(delays(), ["-60s", "-60s"]);
assert.deepEqual(from, ["dusk"]);
