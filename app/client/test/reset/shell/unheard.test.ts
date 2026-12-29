// What was read is kept until the server has confirmed it, and goes again with the next request (SC54).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, wait, type Page } from "../page";

const scene = payload<Wire["Shown"]>("scene_day");
const id = scene.view.scene!.scene_id;

/** The page, with every request noted as it is made, and those named in `down` lost on the way. */
async function on(): Promise<{ p: Page; sent: string[]; down: Set<string> }> {
  const sent: string[] = [], down = new Set<string>();
  const note = (what: string, kind: string): Promise<never> | null => {
    sent.push(what);
    return down.has(kind) ? Promise.reject(new Error("cut off")) : null;
  };
  const p = await page(["scene_day"], (s) => {
    const { look, act, open } = s;
    s.look = (r) => note(`look ${[...r.talk_ids, ...r.end_ids!].join()}`, "look") ?? look(r);
    s.act = (r) => note(r.action.kind, "act") ?? act(r);
    s.open = () => note("open", "open") ?? open();
  });
  await wait(20);
  sent.length = 0;
  return { p, sent, down };
}

// the first report is lost, and the next to go through has both in it
let { p, sent, down } = await on();
down.add("look");
await p.actions.look({ talk_ids: ["first"] }).catch(() => undefined);
down.clear();
await p.actions.look({ talk_ids: ["second"] });
assert.deepEqual(sent, ["look first", "look first,second"]);
await p.actions.look({ talk_ids: ["third"] });
assert.equal(sent.at(-1), "look third", "confirmed, so it isn't sent again");

// with no report to carry them, they go before the next request, and so before a scene's end
({ p, sent, down } = await on());
down.add("look");
await p.actions.look({ talk_ids: ["words"] }).catch(() => undefined);
await p.actions.look({ end_ids: ["edge"] }).catch(() => undefined);
down.clear();
sent.length = 0;
await p.actions.act({ kind: "scene_shown", scene_id: id });
assert.deepEqual(sent, ["look words,edge", "scene_shown"]);

// still lost: the request goes all the same, and they stay kept for the one after
({ p, sent, down } = await on());
down.add("look");
await p.actions.look({ talk_ids: ["words"] }).catch(() => undefined);
sent.length = 0;
await p.actions.open();
assert.deepEqual(sent, ["look words", "open"]);
down.clear();
await p.actions.open();
await p.actions.open();
assert.deepEqual(sent.slice(2), ["look words", "open", "open"]);

// a scene's end that got no answer goes again before the next request, once
({ p, sent, down } = await on());
down.add("act");
assert.equal(await p.actions.act({ kind: "scene_shown", scene_id: id }).catch(() => "no answer"), "no answer");
down.clear();
sent.length = 0;
await p.actions.open();
await p.actions.open();
assert.deepEqual(sent, ["scene_shown", "open", "open"]);

// a mark is no reading: it isn't sent late, when the thing may no longer be as it was seen
({ p, sent, down } = await on());
let looked: Wire["LookRequest"] | undefined;
down.add("look");
await p.actions.look({ card_ids: ["c01"] }).catch(() => undefined);
down.clear();
const { server } = p;
const { look } = server;
server.look = (r) => { looked = r; return look(r); };
await p.actions.look({ talk_ids: ["next"] });
assert.deepEqual(looked!.card_ids, []);
