// A name that the game gives is never sent as the player's (SC37): the page shows the server's word for a mix that isn't saved yet,
// and sends a name only when one was typed.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { FakeEvent } from "../../../fake-dom";
import { page, payload, wait, type Page } from "../../page";
import { add, all, fromMore, headName, one, press, save } from "./helpers";

const GIVEN = "what the server calls it";
const quiet = payload<Wire["Shown"]>("quiet");
quiet.view.mixes = [];
const answer = payload<Wire["Preview"]>("mixes/small_after");
const sent = (p: Page): (string | null)[] => p.server.asked.flatMap((a) => (a.action.kind === "save_mix" ? [a.action.name] : []));

/** A server that says what it would call each mix that it is asked to try. */
const calling = async (names: string[]): Promise<Page> => page(names, (server) => {
  if (names[0] === "quiet") server.open = () => Promise.resolve(structuredClone(quiet));
  server.preview = (request) => Promise.resolve({ ...answer, mix_names: request.trying.flatMap((a) => (a.kind === "save_mix" ? [{ mix: a.mix, name: a.name ?? GIVEN }] : [])) });
});

let p = await calling(["quiet"]);
press(all(p, ".th-head .first")[0]!);
assert.equal(headName(p), "New mix", "nothing in it yet");
add(p);
await wait(200);
assert.equal(headName(p), GIVEN);
press(save(p));
await wait(20);
assert.deepEqual(sent(p), [null]);

const sheet = (q: Page): void => { press(one(q, ".mt-more-open")); };
const field = (q: Page, to: string): void => { Object.assign(one(q, ".ask-name"), { value: to }); };
// the sheet opens with the name in it: left as it is, it is nobody's to keep, by Enter, by closing or for a copy
p = await calling(["mixes/small", "mixes/small_after"]);
press(one(p, ".th-edit"));
sheet(p);
one(p, ".mt-sheet").dispatchEvent(new FakeEvent("submit"));
press(one(p, ".mt-sheet .sheet-actions > button"));
await wait(20);
assert.deepEqual(sent(p), []);
fromMore(p, "Save as new");
await wait(20);
assert.deepEqual(sent(p), [null]);

// what is typed is sent as typed
p = await calling(["mixes/small", "mixes/small_after"]);
press(one(p, ".th-edit"));
sheet(p);
field(p, "Fridays");
press(one(p, ".mt-sheet .sheet-actions > button"));
await wait(20);
assert.deepEqual(sent(p), ["Fridays"]);
