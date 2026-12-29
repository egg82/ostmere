// The bar of an everyday job (851): it goes round once for each fill, from where the server says the job stands, at its pace.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload } from "../page";
import { at, row, send, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const JOB: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true, hour: { price: [], makes: [] } };
const ITEM = 3_600_000;
// 36 000 units a second is a fill in 100 seconds, and a quarter of it is done
const filling = (value: number, rate: number): Card["fill"] => ({ since: base.at, value, rate, limit: null });
const shown = (first: Card["fill"]): Wire["View"] => at([
  { ...JOB, fill: first },
  { ...JOB, fill: null },
  { ...JOB, mixable: false, hour: { price: [], makes: [] }, fill: filling(ITEM / 2, 36_000) },
  { ...JOB, fill: filling(0, ITEM) },
]);
let view = shown(filling(ITEM / 4, 36_000));
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
});
const track = (id: string) => row(p, id).querySelector(".card-track")!;
const bar = (id: string) => row(p, id).querySelector(".card-fill");
const near = (said: string | undefined, want: number): boolean => Math.abs(parseFloat(said ?? "") - want) < 1;

assert.equal(track("x0").hidden, false);
assert.ok(bar("x0")!.classList.contains("turns"));
assert.deepEqual([bar("x0")!.style["--from"], bar("x0")!.style["--left"]], ["0", "100s"]);
assert.ok(near(bar("x0")!.style["animationDelay"], -25), "begun where the job stands");
assert.ok(near(track("x0").style["--done"], 0.25), "the still form, for reduced motion");
assert.equal(bar("x1"), null, "not worked: empty");
assert.ok(bar("x2")!.classList.contains("turns"), "one that works by itself has it too");
// a fill in a second would flicker, so it stands full
assert.ok(bar("x3")!.classList.contains("whole"));

// the same fill keeps the node, so that it doesn't start over; another begins again
const first = bar("x0");
send(p, { ...view });
assert.equal(bar("x0"), first);
send(p, view = shown(filling(ITEM / 2, 72_000)));
assert.ok(bar("x0") !== first);
assert.equal(bar("x0")!.style["--left"], "50s");
// what is done of a round with no hands on it stands where it is (855)
send(p, view = shown(filling(ITEM / 4, 0)));
assert.ok(bar("x0")!.classList.contains("still"));
assert.ok(near(track("x0").style["--done"], 0.25));
send(p, view = shown(null));
assert.equal(bar("x0"), null);
