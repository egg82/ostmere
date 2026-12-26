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
// hung and never shown: it lapses as its scene goes, files or no files, and the ordinary music goes on
for (const missing of [[], ["p"]]) {
  const d = device();
  const page = d.open([bed, tunes, song], missing);
  await page.draw();
  page.state.scene = true;
  await page.open(page.state.sounds, ["l1", "l2"]);
  page.show(["l1"]);
  page.state.scene = false;
  await page.tap();
  await page.pass(20 * 60 * SEC);
  assert.ok(d.heard().includes("one"), `ordinary music after ${missing.length} missing`);
  page.state.scene = true;
  await page.open([bed, tunes, song], ["l2"]);
  page.show(["l2"]);
  assert.equal(d.music.includes("p"), missing.length === 0, "it may still start, with its line shown");
}
// one replaced by another scene's lapses too
{
  const d = device();
  const page = await d.visit([bed]);
  page.state.scene = true;
  const other = sound("other", "music", ["q"], on({ on_line: ["m2"] }));
  await page.open([bed, song], ["l1", "l2"]);
  await page.open([bed, song, other], ["m1", "m2"]);
  page.show(["l2", "m2"]);
  assert.deepEqual(d.music, ["q"]);
}
// far off from its earlier line, 8 dB down, and it comes near over 3 s at its own; its own line first, or both at once, near
{
  const far = sound("far", "music", ["p"], on({ on_line: ["l3"], far_line: ["l2"] }));
  const d = device();
  const page = await d.visit([bed]);
  await page.open([bed, far], ["l1", "l2", "l3"]);
  page.show(["l1"]);
  assert.deepEqual(d.music, []);
  page.show(["l2"]);
  assert.deepEqual(d.ramps, ["p in 0 @0", "p level 0.40 0 @0"]);
  await page.pass(2 * SEC);
  page.show(["l3"]);
  page.show(["l3"]);
  assert.deepEqual(d.ramps.slice(2), ["p level 1.00 3000 @2"]);
  assert.deepEqual(d.music, ["p"], "the one piece throughout");
  assert.deepEqual(d.said(), ["start reason=far_line piece=p", "event=music.near reason=line piece=p".replace("event=music.", "")]);
  for (const shown of [["l3"], ["l2", "l3"]]) {
    const e = device();
    const near = await e.visit([bed]);
    await near.open([bed, far], ["l1", "l2", "l3"]);
    near.show(shown);
    near.show(["l2"]);
    assert.deepEqual(e.ramps, ["p in 0 @0"], shown.join(" "));
  }
}
// its file not there until after its own line: near
{
  const far = sound("far", "music", ["p"], on({ on_line: ["l3"], far_line: ["l2"] }));
  const d = device();
  const page = await d.visit([bed]);
  let come = () => {};
  d.slow.set("p", new Promise<void>((done) => { come = done; }));
  await page.open([bed, far], ["l2", "l3"]);
  page.show(["l2"]);
  page.show(["l3"]);
  come();
  await flush();
  assert.deepEqual(d.ramps, ["p in 0 @0"]);
}
