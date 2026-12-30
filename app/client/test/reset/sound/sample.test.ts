// Letting go of a level where nothing of its kind is playing gives a sample of it (SC65).
import assert from "node:assert/strict";
import { bed, device, MIN, SEC, sound, tunes } from "./device";

// Music: 8 seconds of the piece that would come next, which isn't heard, starts no gap and ends none
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.pass(MIN);
  const kept = d.stored.get("ashfall.reset.music")!;
  await page.sample("music");
  assert.deepEqual(d.music, ["one"]);
  assert.equal(d.stored.get("ashfall.reset.music"), kept, "a sample was kept as something");
  // in at once, and out over the last second of its 8
  await page.pass(6 * SEC);
  assert.deepEqual(d.ramps, ["one in 300 @60"]);
  await page.pass(3 * SEC);
  assert.deepEqual(d.ramps, ["one in 300 @60", "one out 1000 @67"]);
  assert.equal(d.lines.length, 0, "logged as a piece");
  await page.pass(10.5 * MIN);
  assert.deepEqual(d.heard(), ["one"], "the gap ran on, and the sampled piece still comes first");
}

// none while a piece plays, and one let go again takes the place of the last
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.sample("music");
  await page.sample("music");
  assert.deepEqual([d.music.length, d.fades.length], [2, 1]);
  await page.pass(12 * MIN);
  assert.equal(d.heard().length, 1);
  const played = d.music.length;
  await page.sample("music");
  assert.equal(d.music.length, played, "a sample over the piece");
}

// let go again: the next has its whole 8 seconds
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.sample("music");
  await page.pass(5 * SEC);
  await page.sample("music");
  await page.pass(9 * SEC);
  assert.deepEqual(d.ramps.slice(2), ["one in 300 @5", "one out 1000 @12"]);
}

// Ambience: two seconds of a small fire, in over 0.2 s and out over 0.5 s, and no bed: it takes no place and ends none
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.sample("ambience");
  assert.deepEqual(d.ramps, ["small_fire in 200 @0"]);
  await page.pass(3 * SEC);
  assert.deepEqual(d.ramps, ["small_fire in 200 @0", "small_fire out 500 @1.5"]);
  assert.deepEqual([d.beds, d.shots, d.lines], [[], [], []]);
}
// let go again: the one going is ended, and its own end does not cut the next short
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.sample("ambience");
  await page.pass(SEC);
  await page.sample("ambience");
  await page.pass(3 * SEC);
  assert.deepEqual(d.ramps, ["small_fire in 200 @0", "small_fire out 500 @1", "small_fire in 200 @1", "small_fire out 500 @2.5"]);
}
// none where a bed or a one shot can be heard
{
  const d = device();
  const page = await d.visit([tunes]);
  d.sounding = true;
  await page.sample("ambience");
  assert.deepEqual(d.ramps, []);
}
{
  const d = device();
  const page = await d.visit([bed]);
  await page.sample("ambience");
  assert.deepEqual(d.ramps, []);
}

// nothing while muted, at 0, or where no record holds
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.mute(true);
  await page.sample("music");
  await page.sample("ambience");
  await page.mute(false);
  d.picked.music = 0;
  await page.sample("music");
  assert.deepEqual([d.music, d.ramps], [[], []]);
  const bare = await d.visit([sound("gull", "once", ["gull"])]);
  d.picked.music = 50;
  await bare.sample("music");
  // the one-shot's own play, and no sample
  assert.deepEqual(d.music, ["gull"]);
}
