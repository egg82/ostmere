// The level of music and how often it comes (SC62, SC65, SC79), as the player has them in the settings.
import assert from "node:assert/strict";
import { device, HOUR, MIN, SEC } from "./device";

const quietBetween = (d: ReturnType<typeof device>): number[] => {
  const ends = d.lines.filter((l) => l.what.startsWith("event=music.end"));
  return d.starts().slice(1).map((s, i) => (s.at - ends[i]!.at) / MIN);
};

// music at 0 is silent: nothing starts, and the reason that came is not made up for
{
  const d = device();
  d.picked.music = 0;
  const page = await d.visit();
  await page.pass(HOUR);
  d.clock.at += 4 * HOUR;
  await page.tap();
  await page.pass(MIN);
  assert.equal(d.starts().length, 0);
  d.picked.music = 5;
  await page.pass(MIN);
  assert.equal(d.starts().length, 0, "one was made up for");
  await page.pass(HOUR);
  assert.ok(d.why().every((r) => r === "gap") && d.starts().length > 0);
}

// Often: 2 to 4 minutes of quiet
{
  const d = device({ draws: Array.from({ length: 40 }, (_, i) => i % 2) });
  d.picked.plays = "often";
  const page = await d.visit();
  await page.pass(HOUR);
  const quiet = quietBetween(d);
  assert.ok(quiet.length > 4 && quiet.every((q) => q >= 2 && q <= 4.05), `quiet between: ${quiet.join(" ")}`);
  assert.ok(quiet.some((q) => q < 2.1) && quiet.some((q) => q > 3.9));
}

// Seldom: no piece for a gap, and one still for a return
{
  const d = device();
  d.picked.plays = "seldom";
  const page = await d.visit();
  await page.pass(3 * HOUR);
  assert.equal(d.starts().length, 0);
  d.clock.at += 4 * HOUR;
  await page.tap();
  await page.pass(21 * SEC);
  assert.deepEqual(d.why(), ["return"]);
}

// a change takes the quiet that is running: it is drawn anew by the new choice
{
  const d = device();
  const page = await d.visit();
  await page.pass(5 * MIN);
  d.picked.plays = "often";
  await page.pass(3 * MIN - SEC);
  assert.equal(d.starts().length, 0, "not before the new gap");
  await page.pass(2 * SEC);
  assert.equal(d.starts().length, 1, "the old gap went on");
}
{
  const d = device();
  d.picked.plays = "seldom";
  const page = await d.visit();
  await page.pass(HOUR);
  d.picked.plays = "sometimes";
  await page.pass(11 * MIN);
  assert.equal(d.starts().length, 0, "one at once on leaving Seldom");
  await page.pass(MIN);
  assert.equal(d.starts().length, 1);
}

// drawn anew from zero towards a longer quiet too: none of what had passed counts
{
  const d = device();
  d.picked.plays = "often";
  const page = await d.visit();
  await page.pass(2 * MIN);
  d.picked.plays = "sometimes";
  await page.pass(11.5 * MIN - SEC);
  assert.equal(d.starts().length, 0, "what had passed counted");
  await page.pass(2 * SEC);
  assert.equal(d.starts().length, 1);
}

// with Seldom the running quiet is dropped, however little was left of it
{
  const d = device();
  const page = await d.visit();
  await page.pass(11 * MIN);
  d.picked.plays = "seldom";
  await page.pass(HOUR);
  assert.equal(d.starts().length, 0, "the running quiet was kept");
}

// a piece that plays plays on through a change, to its own end
{
  const d = device();
  d.picked.plays = "often";
  const page = await d.visit();
  await page.pass(3 * MIN + SEC);
  assert.equal(d.starts().length, 1);
  for (const plays of ["seldom", "sometimes", "often"] as const) {
    d.picked.plays = plays;
    await page.pass(30 * SEC);
  }
  assert.deepEqual([d.starts().length, d.fades], [1, []]);
  await page.pass(2 * MIN);
  assert.deepEqual(d.said().map((l) => l.replace(/ piece=.*/, "")), ["start reason=gap", "end reason=done"]);
}
