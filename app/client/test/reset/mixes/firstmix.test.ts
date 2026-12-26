// The first mix, as today's page has it: one Save names it as today's does and runs it. Leaving it unsaved keeps it, and the way in says so.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, wait, type Page } from "../page";
import { add, all, button, fromMore, names, press } from "./editor/helpers";

const none = payload<Wire["Shown"]>("quiet");
none.view.mixes = [];
const entry = (p: Page): string => [".offer-both", ".hands-draft"].flatMap((s) => all(p, `.to-day ${s}`)).map((n) => n.textContent).filter(Boolean).join(" \u00b7 ");

let p = await page(["quiet"], (server) => { server.open = () => Promise.resolve(structuredClone(none)); });
assert.equal(entry(p), "New mix");
press(all(p, ".th-head .first")[0]!);
const added = [add(p), add(p)];
press(button(p, "\u2039"));
assert.equal(entry(p), "New mix \u00b7 Unsaved changes");
press(all(p, ".th-head .first")[0]!);
assert.deepEqual(names(p), added, "what was left is still there");

press(button(p, "Save"));
await wait(20);
assert.deepEqual(p.server.asked.map((a) => [a.action.kind, "name" in a.action ? a.action.name : null]), [["save_mix", none.view.own_words.find((w) => w.word === "first_mix")!.text], ["run_mix", null]]);
assert.ok(all(p, ".mix-ask").every((n) => n.hidden), "nothing is asked first");

// a later one is offered its cards' names, and the player's own goes over them
p = await page(["mixes/small", "mixes/small_after"]);
press(all(p, ".th-edit")[0]!);
const given = names(p).join(" + ").slice(0, 40).trim();
fromMore(p, "Save as new");
await wait(20);
assert.deepEqual(p.server.asked.map((a) => a.action.kind), ["save_mix"], "only saved");
assert.equal((p.server.asked[0]!.action as { name: string }).name, given);

// a card that goes on by itself is never offered: the server wouldn't save a mix with it
const alone = structuredClone(none), [byItself] = alone.view.cards.filter((c) => c.most === 0);
byItself!.mixable = false;
p = await page(["quiet"], (server) => { server.open = () => Promise.resolve(alone); });
press(all(p, ".th-head .first")[0]!);
const offers = all(p, ".mix-tile .tile-name").map((n) => n.textContent);
assert.ok(offers.length > 0 && !offers.includes(byItself!.name), `${byItself!.name} is not among ${offers.join(", ")}`);
