// When a piece of music starts, and which (SC62), by a clock that the test winds.
import assert from "node:assert/strict";
import { bed, device, hush, HOUR, lone, MIN, moods, SEC, tunes } from "./device";

// two hours in sight: a piece, then 8 to 15 minutes of quiet, and the beds all through
{
  const d = device({ draws: Array.from({ length: 20 }, (_, i) => i % 2) });
  const page = await d.visit();
  await page.pass(2 * HOUR);
  const ends = d.lines.filter((l) => l.what.startsWith("event=music.end"));
  const quiet = d.starts().slice(1).map((s, i) => (s.at - ends[i]!.at) / MIN);
  assert.ok(quiet.every((q) => q >= 8 && q <= 15.05), `quiet between: ${quiet.join(" ")}`);
  assert.ok(quiet.some((q) => q < 8.1) && quiet.some((q) => q > 14.9), "drawn anew each time");
  assert.ok(d.why().every((r) => r === "gap"));
  assert.deepEqual(d.beds, ["wind on"]);
}
{
  const d = device();
  const page = await d.visit();
  await page.pass(2 * HOUR);
  assert.equal(d.starts().length, 8, "a mean gap and three minute pieces");
  assert.equal(d.starts()[0]!.at - 1_000 * HOUR, 11.5 * MIN, "a device's first opening is no return");
  assert.deepEqual(d.heard(), ["one", "two", "three", "one", "two", "three", "one", "two"]);
  assert.equal(d.said()[0], "start reason=gap piece=one");
  assert.equal(d.said()[1], "end reason=done piece=one");
}

// ten short visits in a day: only the time in sight counts towards the gap, and no reload starts anything
{
  const d = device();
  for (let n = 0; n < 10; n++) {
    const page = await d.visit();
    await page.pass(MIN);
    await page.hide(true);
    await page.pass(30 * MIN);
  }
  assert.equal(d.starts().length, 0, "ten minutes in sight, a gap of eleven and a half");
  const page = await d.visit();
  await page.pass(2 * MIN);
  assert.deepEqual(d.why(), ["gap"]);
}
// a reload in a gap carries the gap on; a reload in a piece leaves a gap to go
{
  const d = device();
  await (await d.visit()).pass(10 * MIN);
  const page = await d.visit();
  assert.equal(d.starts().length, 0);
  await page.pass(2 * MIN);
  assert.equal(d.starts().length, 1);
  const again = await d.visit();
  await again.pass(11 * MIN);
  assert.equal(d.starts().length, 1);
  await again.pass(MIN);
  assert.equal(d.starts().length, 2);
}

// back after 4 hours: a piece 20 seconds after the first tap. After 3: the gap goes on.
for (const [away, why] of [[4 * HOUR, ["return"]], [3 * HOUR, []]] as const) {
  const d = device();
  await (await d.visit()).pass(MIN);
  d.clock.at += away;
  const page = d.open();
  await page.draw();
  await page.pass(MIN);
  assert.equal(d.starts().length, 0, "not before a tap");
  await page.tap();
  await page.pass(19 * SEC);
  assert.equal(d.starts().length, 0);
  await page.pass(2 * SEC);
  assert.deepEqual(d.why(), why);
}
// the same for a tab left hidden
{
  const d = device();
  const page = await d.visit();
  await page.hide(true);
  d.clock.at += 4 * HOUR;
  await page.hide(false);
  await page.pass(MIN);
  await page.tap();
  await page.pass(21 * SEC);
  assert.deepEqual(d.why(), ["return"]);
}

// a season turns in the middle of a piece: it fades over 4 s, and the new one comes 5 s after that
{
  const d = device();
  const page = await d.visit();
  await page.pass(12 * MIN);
  const turned = d.clock.at;
  await page.draw([bed, moods]);
  assert.deepEqual(d.fades, [4000]);
  assert.equal(d.said().at(-1), "end reason=record piece=one");
  await page.pass(8 * SEC);
  assert.equal(d.starts().length, 1);
  await page.pass(2 * SEC);
  assert.equal(d.said().at(-1), "start reason=record piece=low");
  assert.ok(d.starts()[1]!.at - turned >= 9 * SEC);
  assert.deepEqual(d.beds, ["wind on"]);
}
// a record that comes to hold in a gap starts at once, and so does the one that takes over from it
{
  const d = device();
  const page = await d.visit([bed]);
  await page.draw([bed, tunes]);
  await page.pass(SEC);
  assert.deepEqual(d.why(), ["record"]);
  await page.pass(4 * MIN);
  await page.draw([bed, moods]);
  await page.pass(SEC);
  assert.deepEqual(d.why(), ["record", "record"]);
}

// a scene open when the gap ends: it waits for the scene to shut. A piece already playing goes on.
{
  const d = device();
  const page = await d.visit();
  await page.pass(10 * MIN);
  page.state.scene = true;
  await page.pass(10 * MIN);
  assert.equal(d.starts().length, 0);
  page.state.scene = false;
  await page.pass(SEC);
  assert.deepEqual(d.why(), ["gap"]);
  page.state.scene = true;
  await page.pass(MIN);
  assert.equal(d.said().length, 1);
  // and a record that came to hold under a scene waits too
  await page.draw([bed, moods]);
  await page.pass(MIN);
  assert.equal(d.starts().length, 1);
  page.state.scene = false;
  await page.pass(SEC);
  assert.deepEqual(d.why(), ["gap", "record"]);
}

// SC62: a record that comes to hold while the page is hidden starts once the page is seen again
{
  const d = device();
  const page = await d.visit([bed]);
  await page.hide(true);
  await page.draw([bed, tunes]);
  await page.pass(MIN);
  assert.equal(d.starts().length, 0);
  await page.hide(false);
  await page.pass(SEC);
  assert.deepEqual(d.why(), ["record"]);
}
// one that comes while muted or hushed lapses: nothing starts later as if by chance
for (const how of ["muted", "hushed"] as const) {
  const d = device();
  const page = await d.visit([bed]);
  if (how === "muted") await page.mute(true);
  if (how === "hushed") await page.draw([bed, hush]);
  await page.draw(how === "hushed" ? [bed, hush, tunes] : [bed, tunes]);
  await page.pass(MIN);
  if (how === "muted") await page.mute(false);
  if (how === "hushed") await page.draw([bed, tunes]);
  await page.pass(5 * MIN);
  assert.equal(d.starts().length, 0, how);
}
// a gap that ends muted is drawn anew
{
  const d = device();
  const page = await d.visit();
  await page.mute(true);
  await page.pass(12 * MIN);
  await page.mute(false);
  await page.pass(10 * MIN);
  assert.equal(d.starts().length, 0);
  await page.pass(2 * MIN);
  assert.equal(d.starts().length, 1);
}
// a silence that doesn't keep the music fades it, and lifting it starts nothing
{
  const d = device();
  const page = await d.visit();
  await page.pass(12 * MIN);
  await page.draw([bed, tunes, hush]);
  assert.equal(d.said().at(-1), "end reason=silence piece=one");
  await page.draw([bed, tunes]);
  await page.pass(MIN);
  assert.equal(d.starts().length, 1);
}
// cut off for longer than the player carries a piece
{
  const d = device();
  const page = await d.visit();
  await page.pass(12 * MIN);
  await page.hide(true);
  await page.pass(MIN);
  await page.hide(false);
  assert.equal(d.said().at(-1), "end reason=cut piece=one");
  await page.pass(MIN);
  assert.equal(d.starts().length, 1);
}

// never the same twice running, across openings; a record of one piece waits its gap and plays it again
{
  const d = device();
  await (await d.visit()).pass(2 * HOUR);
  await (await d.visit()).pass(2 * HOUR);
  const heard = d.heard();
  assert.ok(heard.length > 10 && heard.every((h, i) => h !== heard[i - 1]), heard.join(" "));
  const one = device();
  await (await one.visit([lone])).pass(30 * MIN);
  assert.deepEqual(one.heard(), ["solo", "solo"]);
}
// a second look at once shares what the first one kept
{
  const d = device();
  const first = await d.visit();
  await first.pass(10 * MIN);
  const second = await d.visit();
  await second.pass(2 * MIN);
  await first.pass(SEC);
  assert.equal(d.starts().length, 1);
}
// a missing recording is passed over
{
  const d = device();
  const page = d.open([bed, tunes], ["one"]);
  await page.draw();
  await page.tap();
  await page.pass(12 * MIN);
  assert.deepEqual(d.heard(), ["two"]);
}
// storage that throws: the page still counts its gaps, and every opening is a first one
{
  const d = device({ broken: true });
  const page = await d.visit();
  await page.pass(15 * MIN);
  assert.equal(d.starts().length, 1);
  d.clock.at += 5 * HOUR;
  const again = await d.visit();
  await again.pass(MIN);
  assert.equal(d.starts().length, 1);
}
