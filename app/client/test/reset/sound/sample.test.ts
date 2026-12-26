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
  await page.pass(7 * SEC);
  assert.deepEqual(d.fades, [], "cut short");
  await page.pass(2 * SEC);
  assert.equal(d.fades.length, 1, "it went on");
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

// Other sounds: the knock of a tap, unless a bed or a one shot is sounding
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.sample("others");
  assert.deepEqual(d.shots, ["tap"]);
  d.sounding = true;
  await page.sample("others");
  assert.deepEqual(d.shots, ["tap"]);
}
{
  const d = device();
  const page = await d.visit([bed]);
  await page.sample("others");
  assert.deepEqual(d.shots, []);
}

// nothing while muted, at 0, or where no record holds
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.mute(true);
  await page.sample("music");
  await page.sample("others");
  await page.mute(false);
  d.picked.music = 0;
  await page.sample("music");
  assert.deepEqual([d.music, d.shots], [[], []]);
  const bare = await d.visit([sound("gull", "once", ["gull"])]);
  d.picked.music = 50;
  await bare.sample("music");
  assert.deepEqual(d.music, []);
}
