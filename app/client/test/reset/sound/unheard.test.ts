// A piece whose level is at 0 plays on unheard (SC62, SC65): it is back with the level, and one that ends there does not
// count as heard. And no sample is given where nothing should be heard.
import assert from "node:assert/strict";
import { device, hush, MIN, SEC, sound, tunes } from "./device";

const heard = (d: ReturnType<typeof device>): string[] => (JSON.parse(d.stored.get("ashfall.reset.music")!) as { heard: string[] }).heard;

// at 0 and back again before its end: the one piece, not faded and not started anew, and heard
{
  const d = device({ draws: [0, 0, 0, 0] });
  const page = await d.visit([tunes]);
  await page.pass(8 * MIN + SEC);
  d.picked.music = 0;
  await page.tap();
  await page.pass(MIN);
  d.picked.music = 60;
  await page.pass(3 * MIN);
  assert.deepEqual([d.music, d.fades], [["one"], []]);
  assert.deepEqual(d.said().map((l) => l.replace(/ piece=.*/, "")), ["start reason=gap", "end reason=done"]);
  assert.deepEqual(heard(d), ["one"]);
}

// ends at 0: not heard, so it comes again, and the gap ran from its end
{
  const d = device({ draws: [0, 0, 0, 0] });
  const page = await d.visit([tunes]);
  await page.pass(8 * MIN + SEC);
  d.picked.music = 0;
  await page.pass(3 * MIN);
  assert.equal(d.lines.length, 2, "it did not play to its end");
  assert.deepEqual(heard(d), []);
  d.picked.music = 100;
  const ended = d.lines[1]!.at;
  await page.pass(8 * MIN);
  assert.deepEqual(d.heard(), ["one", "one"]);
  assert.ok(Math.abs(d.starts()[1]!.at - ended - 8 * MIN) <= SEC, "the gap didn't run from its end");
}

// one heard before keeps its old place in the order
{
  const d = device({ draws: Array<number>(8).fill(0) });
  const page = await d.visit([tunes]);
  await page.pass(3 * (11 * MIN + SEC) + 8 * MIN);
  assert.deepEqual(d.heard(), ["one", "two", "three", "one"]);
  d.picked.music = 0;
  await page.pass(4 * MIN);
  assert.deepEqual(heard(d), ["one", "two", "three"]);
}

// faded for another record while at 0: it ended unheard too
{
  const d = device({ draws: [0, 0, 0] });
  const page = await d.visit([tunes]);
  await page.pass(8 * MIN + SEC);
  d.picked.music = 0;
  await page.draw([sound("lone", "music", ["solo"])]);
  assert.equal(d.fades.length, 1);
  assert.deepEqual(heard(d), []);
}

// no sample in a scene
{
  const d = device();
  const page = await d.visit([tunes]);
  page.state.scene = true;
  await page.sample("music");
  await page.sample("ambience");
  assert.deepEqual([d.music, d.ramps], [[], []]);
}

// nor under a silence, whether or not it keeps the music; and one that is going ends as the silence comes
for (const silence of [hush, sound("dust", "silence", ["drip"], { keeps: ["tunes"] })]) {
  const d = device();
  const page = await d.visit([silence, tunes]);
  await page.sample("music");
  await page.sample("ambience");
  assert.deepEqual(d.ramps, []);
}
{
  const d = device();
  const page = await d.visit([tunes]);
  await page.sample("ambience");
  await page.sample("music");
  await page.draw([hush, tunes]);
  assert.deepEqual(d.ramps.map((r) => r.replace(/ \d+ @.*/, "")), ["small_fire in", "one in", "one out", "small_fire out"]);
}
