// A sound placed on a scene's lines (SC62): it starts with its line, by the fake clock.
import assert from "node:assert/strict";
import { bed, device, flush, SEC, sound, tunes } from "./device";

const on = (more: Partial<{ on_line: string[]; far_line: string[]; off_line: string | null; cut: boolean }> = {}) =>
  ({ placed: { on_line: ["l2", "l3"], far_line: [], off_line: null, cut: false, ...more } });
const song = sound("song", "music", ["p"], on());

// nothing by its condition: not for a gap, a return or its arrival in the view
{
  const d = device();
  const page = await d.visit([bed, song]);
  await page.pass(60 * 60 * SEC);
  assert.deepEqual(d.music, []);
}
// with the tap that shows its line, at once, at its front; the next of its lines starts nothing
{
  const d = device();
  const page = await d.visit([bed]);
  await page.open([bed, song], ["l1", "l2", "l3"]);
  page.show(["l1"]);
  assert.deepEqual(d.music, []);
  page.show(["l2"]);
  assert.deepEqual(d.music, ["p"], "in the tap itself");
  assert.deepEqual(d.ramps, ["p in 0 @0"], "no rise");
  page.show(["l3"]);
  assert.deepEqual(d.music, ["p"]);
  assert.deepEqual(d.said(), ["start reason=line piece=p"]);
  await page.draw([bed]);   // the scene is heard of, and the view lists it no more: it plays out
  await page.pass(4 * 60 * SEC);
  assert.deepEqual(d.said(), ["start reason=line piece=p", "end reason=done piece=p"]);
}
// a file that isn't there in time starts late, from its beginning, and that is logged
{
  const d = device();
  const page = await d.visit([bed]);
  let come = () => {};
  d.slow.set("p", new Promise<void>((done) => { come = done; }));
  await page.open([bed, song], ["l2"]);
  page.show(["l2"]);
  assert.deepEqual(d.music, []);
  come();
  await flush();
  assert.deepEqual(d.music, ["p"]);
  assert.deepEqual(d.said(), ["start reason=line late=true piece=p"]);
}
// at its off_line it ends, by how
for (const [cut, ms] of [[true, 0], [false, 4000]] as const) {
  const d = device();
  const page = await d.visit([bed]);
  await page.open([bed, sound("song", "music", ["p"], on({ off_line: "l5", cut }))], ["l2", "l5"]);
  page.show(["l2"]);
  page.show(["l5"]);
  assert.deepEqual(d.fades, [ms]);
  assert.deepEqual(d.said(), ["start reason=line piece=p", "end reason=off_line piece=p"]);
}
// "Show the rest" shows both at once: it starts, and then ends
{
  const d = device();
  const page = await d.visit([bed]);
  await page.open([bed, sound("song", "music", ["p"], on({ off_line: "l5" }))], ["l2", "l5"]);
  page.show(["l2", "l5"]);
  assert.deepEqual([d.music, d.fades], [["p"], []]);
  await page.pass(SEC);
  assert.deepEqual(d.fades, [4000]);
}
// a bed so placed rises with its line and stays on while the view lists it past its line; a once plays through
{
  const d = device();
  const page = await d.visit([]);
  await page.open([sound("hum", "bed", ["h"], on()), sound("bang", "once", ["b"], on())], ["l2"]);
  assert.deepEqual([d.beds, d.music], [[], []]);
  page.show(["l2"]);
  await flush();
  assert.deepEqual([d.beds, d.music], [["h on"], ["b"]]);
  await page.draw([tunes, sound("hum", "bed", ["h"], on({ on_line: [] }))]);
  assert.deepEqual(d.beds, ["h on"]);
}
// the settings hold: with the sound off, or the music at 0, it doesn't start, and isn't made up
for (const off of ["sound", "level"] as const) {
  const d = device();
  const page = await d.visit([bed]);
  if (off === "sound") await page.mute(true); else d.picked.music = 0;
  await page.open([bed, song], ["l2"]);
  page.show(["l2"]);
  await flush();
  if (off === "sound") await page.mute(false); else d.picked.music = 100;
  page.show(["l3"]);
  await page.pass(SEC);
  assert.deepEqual(d.music, [], off);
}
