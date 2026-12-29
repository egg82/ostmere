// The editor's head says who else uses the mix for as long as somebody does, without More being opened (SC41, 773).
import assert from "node:assert/strict";
import { changed, page, type Page } from "../../page";
import { edit, newMix, one, press } from "./helpers";

const opened = async (also: boolean): Promise<Page> => {
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), (v) => (also ? { ...v, days: [v.days[0]!, { ...v.days[1]!, active: "m1", running: "m1" }] } : v));
  });
  press(p.root.querySelector(".th-edit")!);
  return p;
};
const said = (p: Page): string | null => (one(p, ".mt-users").hidden ? null : one(p, ".mt-users").textContent);

let p = await opened(false);
assert.equal(said(p), null);
// the other one's mix, edited from the player's list, is still theirs too
edit(p, "Sundays");
assert.equal(said(p), "Also used by Bertrand Attercliffe");

p = await opened(true);
assert.equal(said(p), "Also used by Bertrand Attercliffe");
assert.equal(one(p, ".mt-shade").hidden, true);
newMix(p);
assert.equal(said(p), null);
