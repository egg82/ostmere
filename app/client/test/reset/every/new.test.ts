// A new everyday job stands on top, in the group for what is new, until the page is opened after it was used (SC24).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wait, type Page } from "../page";
import { at, row, send, tap, up, type Card, type View } from "../work/tiles";

const JOB: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true };
/** Ten jobs with no share, so those in the block fold, and x1 as `one` has it. */
const jobs = (one: Partial<Card>): View => at(Array.from({ length: 10 }, (_, i) => (i === 1 ? { ...JOB, ...one } : JOB)));
const fresh = jobs({ changes: ["first_shown"] }), used = jobs({});

const tab = (p: Page, id: string) => p.root.querySelector(`.tab[data-tab="${id}"]`)!;
const group = (p: Page, name: string) => p.root.querySelectorAll(".work-group").find((g) => g.classList.contains(name))!;
const ids = (p: Page, name: string): string[] => group(p, name).querySelectorAll(".work-card").filter((c) => !c.hidden).map((c) => c.querySelector(".card-more")!.dataset["card"]!);
const marked = (p: Page): boolean => row(p, "x1").classList.contains("marked");
const leaveAndReturn = async (p: Page): Promise<void> => {
  tab(p, "town").click();
  await wait(20);
  tab(p, "work").click();
  await wait(20);
};
const sent: Wire["LookRequest"][] = [];
const open = async (): Promise<Page> => {
  const p = await up(fresh), look = p.server.look.bind(p.server);
  p.server.look = (r) => { sent.push(r); return look(r); };
  return p;
};
const usedIds = (): string[] => sent.flatMap((r) => r.used_ids ?? []);

const p = await open();
assert.deepEqual(ids(p, "changed"), ["x1"]);
assert.ok(marked(p));
assert.ok(!ids(p, "every_day").includes("x1"));

// looking at it ends nothing: it stands there with its mark, and isn't folded into the block
await leaveAndReturn(p);
await leaveAndReturn(p);
assert.deepEqual(ids(p, "changed"), ["x1"]);
assert.ok(marked(p));
assert.deepEqual(usedIds(), []);

// opened: the server is told, and it moves nowhere while the player is on the page
await tap(p, "x1", ".card-more");
assert.deepEqual(usedIds(), ["x1"]);
send(p, used);
await wait(900);
assert.deepEqual(ids(p, "changed"), ["x1"]);

// the next opening has it in its place in the block, where it has no share and so folds
await leaveAndReturn(p);
assert.equal(group(p, "changed").hidden, true);
assert.ok(!marked(p));
group(p, "every_day").querySelector(".jobs-more")!.click();
assert.deepEqual(ids(p, "every_day").slice(0, 3), ["x0", "x1", "x2"]);
