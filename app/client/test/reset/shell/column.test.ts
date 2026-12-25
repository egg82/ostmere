// A wide page's picture fills its column from edge to edge at its own shape, and is smaller only where the column has no room for that
// over the strip's least (SC77). Its taps stay on its figures at either size. The fake DOM lays nothing out: the column is played here.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { FakeEl, FakeEvent } from "../../fake-dom";
import { page, payload, wait } from "../page";

const COLUMN = 600;
/** How high the column lets the picture be. */
let room = 1000;
const px = (of: string | undefined): number => (of ? parseFloat(of) : Infinity);
Object.defineProperties(FakeEl.prototype, {
  clientWidth: { get(this: FakeEl) { return Math.min(COLUMN, px(this.style["maxWidth"])); } },
  clientHeight: { get(this: FakeEl) { return Math.min(room, this.style["height"] ? px(this.style["height"]) : 100); } },
});
const observers: (() => void)[] = [];
Object.assign(globalThis, { ResizeObserver: class { constructor(private readonly run: () => void) { observers.push(run); } observe(): void { /* run by hand */ } disconnect(): void { /* nothing */ } } });

const got = payload<Wire["Shown"]>("forty_people").view;
const seen = { ...got.picture!, width: 768, height: 448 };
const p = await page(["forty_people"], (server) => {
  Object.assign(document, { documentElement: { style: { setProperty: () => undefined } } });
  Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
  const { open } = server;
  server.open = async () => ({ ...await open.call(server), view: { ...got, scene: null, picture: seen } } as Wire["Shown"]);
});
const at = (part: string): FakeEl => p.root.querySelector(`.scene-box ${part}`)!;
const sized = async (high: number): Promise<{ art: number[]; narrowed: string }> => {
  room = high;
  for (const run of observers) run();
  await wait(20);
  return { art: [px(at(".looking-art").style["width"]), px(at(".looking-art").style["height"])], narrowed: at(".looking-box").style["maxWidth"] ?? "" };
};
/** A press on the figure drawn there tells who it is. */
const lands = (scale: number): void => {
  const f = seen.figures[0]!, button = p.root.querySelector(`.scene-box .figure-tap[data-person="${f.person}"]`)!;
  assert.deepEqual([px(button.style["left"]), px(button.style["top"])], [f.x * scale, f.y * scale]);
  at(".looking-art").dispatchEvent(new FakeEvent("click", { detail: 1, clientX: f.x * scale, clientY: f.y * scale - 20 }));
  assert.equal(at(".who-card").hidden, false);
  at(".who-close").click();
};

assert.deepEqual(await sized(1000), { art: [600, 350], narrowed: "600px" }, "the column's width, at the drawing's shape");
lands(600 / 768);
assert.deepEqual(await sized(280), { art: [480, 280], narrowed: "480px" }, "a low window");
lands(280 / 448);
assert.deepEqual(await sized(1000), { art: [600, 350], narrowed: "600px" }, "and back");

// nothing stands beside it, and a longer scene's picture is as wide
const css = readFileSync("src/reset/css/frame.css", "utf8");
assert.ok(/^ {2}\.stage > \.scene-box,[^{]*\{[^}]*padding: 0;/m.test(css), "no bars round the camp's picture");
assert.ok(/^ {2}\.telling :is\(\.scene-screen, \.end-screen\) \{[^}]*padding: 0;/m.test(css), "nor round a scene's");
assert.ok(/^ {2}\.left > \.strip \{[^}]*flex: 1 1 0; min-height: min\(8\.6rem, 22vh\);/m.test(css), "the strip keeps today's least and takes the rest");
assert.ok(/^ {2}\.left > \.stage \{[^}]*flex: 0 1 auto; min-height: 0;/m.test(css), "the picture gives way only to that");
