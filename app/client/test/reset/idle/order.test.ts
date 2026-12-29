// Those who are idle come first in their group (SC72).
import assert from "node:assert/strict";
import { name, town } from "./view";

const names = async (them: boolean): Promise<string[]> => (await town({ them, me: false })).root.querySelectorAll(".townsfolk .crew")
  .find((c) => c.querySelectorAll(".person-name").some((n) => n.textContent.includes(name)))!.querySelectorAll(".person-name").map((n) => n.textContent);
const busy = await names(false);
assert.ok(busy.findIndex((n) => n.includes(name)) > 0, "the case is somebody who isn't first");
assert.equal((await names(true))[0], name);
