// The new game's page over HTTP: the order of its requests from a browser with no game to its first view, and what it says when
// the server can't be reached.
import assert from "node:assert/strict";
import { fixtureArt } from "../../fixtures/reset-art";
import { httpApi } from "../../src/api/api";
import { Actions } from "../../src/reset/shell/actions";
import { enter } from "../../src/reset/shell/enter";
import { Held } from "../../src/reset/shell/held";
import { Served } from "../../src/reset/shell/served";
import { Shell } from "../../src/reset/shell/shell";
import { fakeDocument, install } from "../fake-dom";
import { payload, wait } from "./page";

type Sent = { path: string; body: unknown };
type Given = { status: number; body?: unknown } | "nothing";
const quiet = payload<Extract<ReturnType<typeof payload>, { kind: "view" }>>("quiet");
const catching = payload("catching_up");
const none = (code: string, status: number): Given => ({ status, body: { code, message: "" } });

function answers(given: Given[]): Sent[] {
  const sent: Sent[] = [];
  globalThis.fetch = ((path: string, init?: RequestInit) => {
    if (!path.startsWith("/api/town")) return Promise.resolve(new Response("{}"));
    sent.push({ path, body: JSON.parse(String(init?.body)) as unknown });
    const got = given.shift();
    if (got === undefined) throw new Error(`nothing answers ${path}`);
    return got === "nothing" ? Promise.reject(new TypeError("no answer")) : Promise.resolve(new Response(got.body === undefined ? null : JSON.stringify(got.body), { status: got.status }));
  }) as typeof fetch;
  return sent;
}

async function visit(given: Given[], path = "/new"): Promise<{ sent: Sent[]; root: HTMLElement; begin: HTMLButtonElement; away: HTMLElement; limited: HTMLElement; went: string[] }> {
  install();
  const went: string[] = [];
  Object.assign(location, { pathname: path, replace: (to: string) => { went.push(to); } });
  Object.assign(globalThis, { IntersectionObserver: class { observe(): void { /* nothing is seen */ } unobserve(): void { /* nor kept */ } }, getComputedStyle: () => ({ bottom: "0px" }) });
  Object.assign(window, { scrollTo: () => undefined, scrollBy: () => undefined });
  const sent = answers(given);
  const root = document.createElement("div"), way = document.createElement("main"), begin = document.createElement("button"), away = document.createElement("p"), limited = document.createElement("p");
  begin.hidden = away.hidden = limited.hidden = true;
  way.append(begin, away, limited);
  fakeDocument.body.replaceChildren(way as never, root as never);
  const server = new Served();
  await enter({ way, begin, away, limited }, server, async () => {
    const held = new Held(), actions = new Actions(server, held);
    new Shell(root, held, actions, fixtureArt, (text) => server.feedback(text), httpApi);
    await actions.open();
  });
  return { sent, root, begin, away, limited, went };
}

// a new browser, and an account with old games alone: nothing is made until the button, and the first view is what begin answered
for (const gone of [none("no_account", 401), none("not_found", 404)]) {
  const { sent, root, begin } = await visit([gone, gone, { status: 200, body: quiet }]);
  assert.deepEqual(sent, [{ path: "/api/town/open", body: { arriving: true } }]);
  assert.equal(begin.hidden, false);
  begin.click();
  await wait(5);
  assert.deepEqual(sent.map((s) => s.path), ["/api/town/open", "/api/town/open", "/api/town"]);
  const second = (sent[2]!.body as { second_of_day: number }).second_of_day;
  assert.ok(Number.isInteger(second) && second >= 0 && second < 86400, `second_of_day ${second}`);
  assert.ok(root.querySelector(".home-screen"), "the game isn't up");
}

// a game that is there opens by itself; one still catching up is asked as arriving until its view comes, and from then on not
{
  const { sent, root } = await visit([{ status: 200, body: catching }, { status: 200, body: quiet }]);
  assert.ok(root.querySelector(".home-screen"), "the game isn't up");
  assert.deepEqual(sent.map((s) => s.body), [{ arriving: true }, { arriving: true }]);
  const server = new Served(), later = answers([{ status: 200, body: quiet }, { status: 200, body: quiet }, { status: 204 }]);
  await server.open();
  await server.open();
  await server.look({ card_ids: [], question_ids: [], page_ids: [], note_ids: [], other_ids: [], people_ids: [], talk_ids: ["l1"], end_ids: [] });
  assert.deepEqual(later.slice(0, 2).map((s) => s.body), [{ arriving: true }, { arriving: false }]);
}

// too many new games from here: the page says that, and not that the server can't be reached; Begin stays to be tried later
{
  const gone = none("no_account", 401);
  const { begin, away, limited, root } = await visit([gone, gone, none("rate_limited", 429), gone, { status: 200, body: quiet }]);
  begin.click();
  await wait(5);
  assert.deepEqual([limited.hidden, away.hidden, begin.hidden, begin.disabled], [false, true, false, false]);
  begin.click();
  await wait(5);
  assert.equal(limited.hidden, true);
  assert.ok(root.querySelector(".home-screen"), "the game isn't up");
}

// no answer: the page says so and never begins a game over one that may be there
{
  const { sent, begin, away, root } = await visit(["nothing", { status: 200, body: quiet }]);
  assert.equal(away.hidden, false);
  begin.click();
  await wait(5);
  assert.deepEqual(sent.map((s) => s.path), ["/api/town/open", "/api/town/open"]);
  assert.ok(root.querySelector(".home-screen"), "the game isn't up");
}

// after the release the game's page is at /play, which has no way to join and no privacy link: with no game it goes to the front page
for (const gone of [none("no_account", 401), none("not_found", 404)]) {
  const { sent, begin, went } = await visit([gone], "/play");
  assert.deepEqual(went, ["/"]);
  assert.equal(begin.hidden, true);
  assert.equal(sent.length, 1);
}
// but never on a failure to ask; once the server answers that there is none, it goes then, and begins nothing
{
  const { sent, begin, went } = await visit(["nothing", none("no_account", 401)], "/play");
  assert.deepEqual(went, []);
  begin.click();
  await wait(5);
  assert.deepEqual(went, ["/"]);
  assert.deepEqual(sent.map((s) => s.path), ["/api/town/open", "/api/town/open"]);
}
// a game that is there stays, and before the release /new shows its own way in
{
  const there = await visit([{ status: 200, body: quiet }], "/play");
  assert.deepEqual(there.went, []);
  assert.ok(there.root.querySelector(".home-screen"), "the game isn't up");
  const before = await visit([none("no_account", 401)]);
  assert.deepEqual(before.went, []);
  assert.equal(before.begin.hidden, false);
}
