// The groups have headings only with four cards or more, an everyday job and a place's row not counted, in two groups or more;
// the everyday block has its own whenever anything stands above it. All judged as the page is opened (SC22).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { at, send, up, type Card, type View } from "../tiles";
import type { Page } from "../../page";

const NEXT: Partial<Card> = { group: "could_start" };
const GOING: Partial<Card> = { group: "under_way" };
const DAY: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true, hour: { price: [], makes: [] } };
const STANDING: Partial<Card> = { group: null, at_place: { id: "mill", name: "Mill" } };
const headed = (p: Page): string[] => p.root.querySelector(".work-page")!.querySelectorAll(".group-title").filter((t) => !t.hidden && !t.parent!.hidden).map((t) => t.textContent);
const shown = async (view: View): Promise<string[]> => headed(await up(view));

assert.deepEqual(await shown(at([GOING, NEXT, NEXT])), [], "three cards");
assert.deepEqual(await shown(at([NEXT, NEXT, NEXT, NEXT])), [], "one group");
assert.deepEqual(await shown(at([GOING, NEXT, NEXT, NEXT])), ["Under way 1", "Could be started 3"]);
assert.deepEqual(await shown(at([GOING, NEXT, NEXT, DAY, DAY, DAY])), ["Every day"], "everyday jobs aren't counted, and their block has its heading under any card");
assert.deepEqual(await shown(at([{ group: "goal" }, DAY])), ["Every day"], "the goal's own card stands above it too");
assert.deepEqual(await shown(at([DAY, DAY])), [], "alone on the page it has none");
assert.deepEqual(await shown(at([GOING, NEXT, NEXT, STANDING])), [], "a place's row isn't counted");
assert.deepEqual(await shown(at([NEXT, NEXT, NEXT, NEXT, DAY])), ["Could be started 4", "Every day"], "the everyday jobs are a group");

let p = await up(at([GOING, NEXT, NEXT, NEXT]));
send(p, at([GOING, NEXT, NEXT]));
assert.deepEqual(headed(p).map((t) => t.replace(/ \d+$/, "")), ["Under way", "Could be started"], "held while the page is open");
p = await up(at([GOING, NEXT, NEXT]));
send(p, at([GOING, NEXT, NEXT, NEXT]));
assert.deepEqual(headed(p), [], "none comes while the page is open");

// with no headings there is no gap between the groups; one that has its heading stands off from what is above it
const css = readFileSync("src/reset/css/work.css", "utf8");
assert.ok(/^\.work-group \+ \.work-group:has\(> \.group-title:not\(\[hidden\]\)\), \.work-goal:not\(\[hidden\]\) \+ \.work-group:has\(> \.group-title:not\(\[hidden\]\)\) \{ margin-top: 1\.25rem; \}$/m.test(css));
assert.ok(!/\.work-group \+ \.work-group[ ,{]/.test(css), "a gap without a heading");
