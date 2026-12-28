// Where somebody else has the mix too, straight, by a rule or inside one of theirs, Save changes it for all of them, and "Copy and use"
// beside it saves a copy for the person whose day is open (SC39).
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
const copy = (p: Page): { hidden: boolean; textContent: string } & ReturnType<typeof save> => one(p, ".mt-foot > .mt-copy");
const sent = async (p: Page, button: ReturnType<typeof save>): Promise<Wire["ActRequest"]["action"][]> => {
  press(button);
  await wait(20);
  return p.server.asked.map((a) => a.action);
};

const alone = await opened(() => undefined);
edit(alone);
assert.deepEqual([save(alone).textContent, save(alone).hidden, copy(alone).hidden], ["Save", false, true]);

const cases: [string, Change][] = [
  ["straight", (v) => { v.days[1].active = "m1"; }],
  ["by a rule", (v) => { v.days[1].rules = [{ kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }]; }],
  ["inside one of theirs", (v) => { v.mixes[1].parts = [{ kind: "mix", mix: "m1", share: 5000 }]; v.days[1].active = v.days[1].running = "m2"; }],
];
for (const [how, change] of cases) {
  const p = await opened(change);
  assert.equal(copy(p).hidden, true, `nothing changed: ${how}`);
  edit(p);
  assert.deepEqual([save(p).textContent, copy(p).textContent, copy(p).hidden], ["Save", "Copy and use", false], how);
}

// on the player's day and on another's, whose mix the player has too
for (const [whose, change] of [["player", cases[0]![1]], ["p01", (v) => { v.days[1].active = v.days[1].running = "m1"; }]] as [string, Change][]) {
  for (const by of [save, copy]) {
    const p = await opened(change);
    if (whose !== "player") choose(p, ".head-pick", whose);
    edit(p);
    const [first] = await sent(p, by(p));
    if (by === save) assert.ok(first?.kind === "save_mix" && first.mix === "m1", `for all of them: ${whose}`);
    else assert.ok(first?.kind === "save_own" && first.owner === whose && first.shared === "m1" && first.mix !== "m1", `a copy for ${whose}`);
  }
}
