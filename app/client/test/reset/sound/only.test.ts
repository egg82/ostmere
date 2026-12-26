// A placed piece is its scene's only music (SC62): the piece that was playing fades as the scene opens, nothing starts while
// it plays, and the gap runs from its end.
import assert from "node:assert/strict";
import { bed, device, flush, HOUR, hush, MIN, moods, SEC, sound, tunes } from "./device";

const on = (more: Partial<{ off_line: string | null; cut: boolean }> = {}) =>
  ({ placed: { on_line: ["l2"], far_line: [], off_line: null, cut: false, ...more } });
const song = sound("song", "music", ["p"], on());

/** A page with a piece playing. */
async function playing() {
  const d = device();
  const page = await d.visit([bed, tunes]);
  await page.pass(12 * MIN);
  assert.equal(d.heard().length, 1);
  return { d, page };
}

// as the scene opens, before its line: what was playing fades over 4 s
{
  const { d, page } = await playing();
  page.state.scene = true;
  await page.open([bed, tunes, song], ["l1", "l2"]);
  assert.deepEqual(d.fades, [4000]);
  assert.ok(d.said().at(-1)!.startsWith("end reason=placed piece="));
  // the line not yet shown: no gap starts one meanwhile
  await page.pass(HOUR);
  assert.equal(d.heard().length, 1);
  // the gap runs from the placed piece's end
  page.show(["l2"]);
  page.state.scene = false;
  await page.draw([bed, tunes]);
  await page.pass(3 * MIN + SEC);
  assert.equal(d.said().at(-1), "end reason=done piece=p");
  await page.pass(8 * MIN - 2 * SEC);
  assert.equal(d.heard().length, 2, "p alone since");
  await page.pass(8 * MIN);
  assert.equal(d.why().at(-1), "gap");
}
// a record that comes to hold in the scene starts nothing, then or after
{
  const { d, page } = await playing();
  await page.open([bed, tunes, song], ["l2"]);
  page.show(["l2"]);
  await page.draw([bed, moods]);
  await page.pass(3 * MIN + SEC);
  await page.pass(5 * MIN);
  assert.deepEqual(d.music.slice(1), ["p"]);
}
// with no gap or fade to wait out, a record new with the view that brings the scene starts nothing either
{
  const d = device();
  const page = await d.visit([bed]);
  d.slow.set("low", new Promise<void>(() => {}));
  await page.open([bed, moods, song], ["l2"]);
  page.show(["l2"]);
  await page.pass(10 * MIN);
  assert.deepEqual(d.music, ["p"]);
}
// an earlier placed piece is faded as a later one's scene opens, and two never play at once
{
  const d = device();
  const page = await d.visit([bed]);
  await page.open([bed, song], ["l2"]);
  page.show(["l2"]);
  const next = sound("next", "music", ["q"], { placed: { on_line: ["m1"], far_line: [], off_line: null, cut: false } });
  await page.open([bed, next], ["m1"]);
  assert.deepEqual(d.fades, [4000]);
  assert.deepEqual(d.said(), ["start reason=line piece=p", "end reason=placed piece=p"]);
}
// a level let go plays no sample over it
{
  const d = device();
  const page = await d.visit([bed, tunes]);
  await page.open([bed, tunes, song], ["l2"]);
  page.show(["l2"]);
  await page.sample("music");
  assert.deepEqual(d.music, ["p"]);
}
// a silence doesn't take it: it starts under one, and a bed so placed does too
{
  const d = device();
  const page = await d.visit([bed, hush]);
  await page.open([bed, hush, song, sound("hum", "bed", ["h"], on())], ["l2"]);
  page.show(["l2"]);
  await flush();
  assert.deepEqual(d.music, ["p"]);
  assert.deepEqual(d.beds.filter((b) => b.endsWith("on")).sort(), ["drip on", "h on", "wind on"]);
  await page.pass(SEC);
  assert.deepEqual(d.fades, []);
}
// a record with no recording plays nothing, fades nothing, takes no bed's place and is not logged
{
  const { d, page } = await playing();
  const none = [sound("mute", "music", [], on()), sound("bare", "bed", [], on())];
  const logged = d.lines.length;
  await page.open([bed, tunes, ...none], ["l2"]);
  page.show(["l2"]);
  await page.draw([bed, tunes]);
  await flush();
  assert.deepEqual([d.fades, d.lines.length, d.music.length], [[], logged, 1]);
}
// a bed with no off_line goes when its record stops holding, and one the view lists past its line comes on with the page
{
  const d = device();
  const page = await d.visit([]);
  const hum = sound("hum", "bed", ["h"], on());
  await page.open([hum], ["l2"]);
  page.show(["l2"]);
  const past = { ...hum, placed: { on_line: [], far_line: [], off_line: null, cut: false } };
  await page.draw([past]);
  assert.deepEqual(d.beds, ["h on"]);
  await page.draw([]);
  assert.deepEqual(d.beds, ["h on", "h off"]);
  assert.deepEqual(d.said(), ["event=sound.start reason=line piece=h", "event=sound.end reason=record piece=h"]);
  await page.draw([past]);
  assert.deepEqual(d.beds, ["h on", "h off", "h on"]);
  assert.equal(d.said().at(-1), "event=sound.start reason=record piece=h");
}
// all the parts of a sound that plays once are stopped at its off_line, though one is over
{
  const d = device();
  const page = await d.visit([]);
  await page.open([sound("bang", "once", ["b", "c"], on({ off_line: "l5", cut: true }))], ["l2", "l5"]);
  page.show(["l2"]);
  page.show(["l5"]);
  assert.deepEqual(d.fades, [0, 0]);
}
