// What the player has gone past is heard by the server, however slow the line, or it is shown again (EN78, SC54).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { Action } from "../../../src/reset/shell/actions";
import type { Reply } from "../../../src/reset/shell/server";
import type { FixtureServer } from "../../../fixtures/reset-server";
import { changed, page, payload, wait, type Page } from "../page";

const scene = payload<Wire["Shown"]>("scene_day");
const shown: Action = { kind: "scene_shown", scene_id: scene.view.scene!.scene_id };
const sent: Action = { kind: "send", card: "c01", person_ids: [] };
const COUNT = scene.view.actions;

/** One request's fate: it arrives and is answered, its answer is lost, it never arrives, or it is refused as this. */
type Fate = "answered" | "answer lost" | "lost" | Wire["Refused"]["why"];

/** The server's count of actions (game/counts.py) over the fixture server, and what becomes of each request. */
function counting(server: FixtureServer, fates: Fate[] = []): { asked: { after: number; kind: string; got: string }[]; hold(): () => void } {
  const act = server.act;
  const asked: { after: number; kind: string; got: string }[] = [];
  let count = COUNT, last = "", held: Promise<void> | null = null;
  const say = async (why: Wire["Refused"]["why"]): Promise<Reply> => {
    const now = await server.open();
    return { kind: "refused", why, blocked: null, cannot_go: [], view: why === "stale" && now.kind === "view" ? now.view : null };
  };
  server.act = async (request) => {
    const fate = fates.shift() ?? "answered";
    const row = { after: request.after, kind: request.action.kind, got: fate as string };
    asked.push(row);
    if (fate === "lost") throw new Error("cut off");
    if (fate !== "answered" && fate !== "answer lost") return say(fate);
    const mark = JSON.stringify(request.action);
    let got: Reply;
    if (request.after === count) {
      got = await act(request);
      count += 1;
      last = mark;
    } else if (request.after === count - 1 && mark === last) {
      row.got = "repeat";
      got = await server.open();
    } else {
      row.got = "stale";
      got = await say("stale");
    }
    const wait = held;
    held = null;
    if (wait) await wait;
    if (fate === "answer lost") throw new Error("cut off");
    return got;
  };
  return { asked, hold: () => { let release = (): void => undefined; held = new Promise((done) => { release = done; }); return release; } };
}

/** The page on a scene, its requests meeting these fates. */
async function onScene(fates: Fate[] = [], then: string[] = []): Promise<{ p: Page; net: ReturnType<typeof counting> }> {
  let net!: ReturnType<typeof counting>;
  const p = await page(["scene_day", ...then], (server) => { net = counting(server, fates); });
  return { p, net };
}
const onIt = (p: Page): boolean => p.root.querySelector(".scene-screen") !== null;
const goOn = async (p: Page): Promise<void> => { p.main().click(); await wait(20); };
const got = (net: ReturnType<typeof counting>): string[] => net.asked.map((a) => `${a.after - COUNT} ${a.got}`);

// Another action's answer is still to come when the scene is gone past: scene_shown goes in its turn, with that turn's count
let p: Page, net: ReturnType<typeof counting>;
let release: () => void;
net = undefined!;
p = await page(["quiet"], (server) => { net = counting(server); });
release = net.hold();
const first = p.actions.act(sent);
const second = p.actions.act(shown);
await wait();
release();
assert.equal(await first, null);
assert.equal(await second, null, "going past a scene was refused for what was pressed before it");
assert.deepEqual(got(net), ["0 answered", "1 answered"]);

// but a decision on what the answer before it changed keeps the count it was made against, and is still refused
p = await page(["quiet"], (server) => {
  const { act } = server;
  server.act = async (request) => changed(await act.call(server, request), (v) => ({ ...v, cards: v.cards.map((c) => (c.card === "c02" ? { ...c, stage: c.stage + 1 } : c)) }));
  net = counting(server);
});
release = net.hold();
const one = p.actions.act(sent);
const other = p.actions.act({ kind: "send", card: "c02", person_ids: [] });
await wait();
release();
await one;
assert.equal((await other)?.why, "stale");

// refused as stale once: told again with the new count, and left
({ p, net } = await onScene(["stale"]));
await goOn(p);
assert.deepEqual(got(net), ["0 stale", "0 answered"]);
assert.ok(!onIt(p));

// applied but its answer lost: sent again with the same count, which the server knows for a repeat
({ p, net } = await onScene(["answer lost"]));
await goOn(p);
assert.deepEqual(got(net), ["0 answer lost", "0 repeat"]);
assert.ok(!onIt(p));

// the server says it has no such scene still to show: it has it already
({ p, net } = await onScene(["gone"]));
await goOn(p);
assert.equal(net.asked.length, 1);
assert.ok(!onIt(p));

// neither try was taken: the scene is still shown, the button says to try again, and nothing asks by itself
const word = (id: string): string => scene.view.own_words.find((w) => w.word === id)!.text;
for (const fate of ["lost", "stale"] as const) {
  ({ p, net } = await onScene([fate, fate, fate, fate]));
  assert.equal(net.asked.length, 2, "told at its last line, and once more");
  await goOn(p);
  assert.equal(net.asked.length, 4);
  await wait(150);
  assert.equal(net.asked.length, 4, "it asks by itself");
  assert.ok(onIt(p), `gone past though the server never took it (${fate})`);
  assert.equal(p.main().textContent, word("try_again"));
  await goOn(p);
  assert.equal(net.asked.length, 5);
  assert.ok(!onIt(p));
}

// the coming home, a job's words and the end screen are told by a look: asked again once, and shown again if neither got there
// Two lines of a finished job in the opening, which are told as a scene: no payload holds them.
const line = (id: string): Wire["Line"] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const job = (v: Wire["View"]): Wire["View"] => ({ ...v, home: [], opened: { open_parts: [], open_skills: [] }, scene: null, top_line: null,
  ended: [{ card: "c1", name: "the job", result: null, lines: [line("a"), line("b")], hurts: [], brought: [], left_undone: false, replaced: false, at: 5, unheard: true }] });
for (const [name, first_screen, change] of [["home/hard", ".home-part", (v: Wire["View"]) => ({ ...v, scene: null })], ["first_day", ".scene-screen", job], ["edge_end", ".end-screen", null]] as const) {
  for (const lost of [0, 1, 2]) {
    let looks = 0;
    p = await page([name], (server) => {
      const { look, open } = server;
      if (change) server.open = async () => changed(await open.call(server), change);
      server.look = (request) => (request.talk_ids.length + request.end_ids!.length > 0 && looks++ < lost ? Promise.reject(new Error("cut off")) : look(request));
    });
    assert.ok(p.root.querySelector(first_screen), `${name} isn't up`);
    for (let i = 0; i < 4 && looks === 0; i++) await goOn(p);
    assert.equal(looks, lost === 0 ? 1 : 2, `${name}, ${lost} lost`);
    assert.ok(!p.root.querySelector(first_screen), `${name}, ${lost} lost: still up`);
    await p.actions.open();   // the next view
    await wait(80);
    assert.equal(p.root.querySelector(first_screen) !== null, lost === 2, `${name}, ${lost} lost: the next view`);
  }
}
