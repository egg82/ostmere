// Where somebody else has the mix too, straight, by a rule or inside one of theirs, Save is two buttons: one for this day alone, which
// saves a copy, and one for all of them (773, SC39).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, choose, page, wait, type Page } from "../../page";
import { one, open, press, save, type } from "../editor/helpers";

type Change = (v: any) => void;   // a test's edit of a copy of a view

const opened = async (change: Change): Promise<Page> => {
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    const real = server.open.bind(server);
    server.open = async () => changed(await real(), (v) => { const copy = structuredClone(v); change(copy); return copy; });
  });
  press(p.root.querySelector(".th-edit")!);
  return p;
};
const edit = (p: Page): void => { type(p, 0, "5"); open(p, 0); };
const all = (p: Page): { hidden: boolean; textContent: string } & ReturnType<typeof save> => one(p, ".mt-foot > .mt-save-all");
const sent = async (p: Page, button: ReturnType<typeof save>): Promise<Wire["ActRequest"]["action"][]> => {
  press(button);
  await wait(20);
  return p.server.asked.map((a) => a.action);
};

const alone = await opened(() => undefined);
edit(alone);
assert.deepEqual([save(alone).textContent, save(alone).hidden, all(alone).hidden], ["Save", false, true]);

const cases: [string, Change][] = [
  ["straight", (v) => { v.days[1].active = "m1"; }],
  ["by a rule", (v) => { v.days[1].rules = [{ kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }]; }],
  ["inside one of theirs", (v) => { v.mixes[1].parts = [{ kind: "mix", mix: "m1", share: 5000 }]; v.days[1].active = v.days[1].running = "m2"; }],
];
for (const [how, change] of cases) {
  const p = await opened(change);
  assert.equal(all(p).hidden, true, `nothing changed: ${how}`);
  edit(p);
  assert.deepEqual([save(p).textContent, all(p).textContent, all(p).hidden], ["Only for you", "For all of you", false], how);
}

const mine = await opened(cases[0]![1]);
edit(mine);
const [own] = await sent(mine, save(mine));
assert.ok(own?.kind === "save_own", "only for you");
assert.deepEqual([own.owner, own.shared, own.mix !== "m1"], ["player", "m1", true]);

const both = await opened(cases[0]![1]);
edit(both);
const [every] = await sent(both, all(both));
assert.ok(every?.kind === "save_mix" && every.mix === "m1", "for all of them");

// on another person's day, whose mix the player has too
const theirs = await opened((v) => { v.days[1].active = v.days[1].running = "m1"; });
choose(theirs, ".head-pick", "p01");
edit(theirs);
assert.equal(save(theirs).textContent, "Only for Bertrand Attercliffe");
const [for_them] = await sent(theirs, save(theirs));
assert.ok(for_them?.kind === "save_own" && for_them.owner === "p01", "only for them");
