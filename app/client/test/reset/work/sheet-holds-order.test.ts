// As a sheet opens and shuts no tile changes its place in the list, and none is added or taken (SC22, SC23).
import assert from "node:assert/strict";
import type { FakeEl } from "../../fake-dom";
import { at, send, sheet, tap, up, type Card, type View } from "./tiles";
import type { Page } from "../page";

const tiles = (p: Page): FakeEl[] => p.root.querySelectorAll(".work-card");
const cards: Partial<Card>[] = [{ group: "under_way", ready_at: 1e9 }, {}, { most: 2, least: 1 }, {}];

for (const opened of [null, { open_parts: ["mix"], open_skills: [] }] satisfies View["opened"][]) {
  const p = await up(at(cards, { opened }));
  const was = tiles(p);
  const same = (when: string): void => {
    const now = tiles(p);
    assert.equal(now.length, was.length, when);
    assert.ok(now.every((n, i) => n === was[i]), when);
  };
  for (const on of [".card-more", ".card-tap"]) {
    await tap(p, "x2", on);
    assert.ok(sheet(p, "x2").open);
    same(`${on}: open`);
    // the server's next view has them in another order and in other groups
    send(p, at([{}, { group: "changed", changes: ["price"] }, { most: 2, least: 1 }, { group: "under_way", ready_at: 1e9 }], { opened }));
    same(`${on}: a view while open`);
    sheet(p, "x2").close();
    same(`${on}: shut`);
  }
}
