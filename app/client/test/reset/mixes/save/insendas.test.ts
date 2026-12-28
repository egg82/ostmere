// The same as insend.test.ts by the sheet of More and by "Copy and use": a copy, a new name, and a mix that another has too.
import assert from "node:assert/strict";
import { FakeEvent } from "../../../fake-dom";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, wait } from "../../page";
import { fromMore, nudge, one, press } from "../editor/helpers";
import { stays } from "./insend";
import { on } from "./lostsave";

// save as new, of a mix with a change and of one with none
for (const before of [true, false]) {
  const { p } = await on();
  if (before) nudge(p, 0, "less");
  await stays(p, () => { fromMore(p, "Save as new"); });
}

// a new name is on its way
{
  const { p } = await on();
  await stays(p, () => {
    press(one(p, ".mt-more-open"));
    Object.assign(one(p, ".mt-sheet input"), { value: "Another" });
    one(p, ".mt-sheet").dispatchEvent(new FakeEvent("submit"));
  });
}

// a copy for this day, of a mix that another has too
{
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    const open = server.open.bind(server);
    // the fixtures' server keeps no copy of its own accord
    const copies = (): Wire["Mix"][] => server.asked.flatMap(({ action: a }) => (a.kind === "save_own" ? [{ mix: a.mix, name: "Its copy", parts: a.parts, retired: null }] : []));
    server.open = async () => changed(await open(), (v: Wire["View"]) => ({ ...v, mixes: [...v.mixes, ...copies()], days: v.days.map((d, i) => (i === 1 ? { ...d, active: "m1" } : d)) }));
    const act = server.act.bind(server);
    server.act = async (request) => { await act(request); return server.open(); };
  });
  press(p.root.querySelector(".th-edit")!);
  await wait(10);
  nudge(p, 0, "less");
  await stays(p, () => { press(one(p, ".mt-foot > .mt-copy")); });
  assert.deepEqual(p.server.asked.map((a) => a.action.kind), ["save_own"]);
}
