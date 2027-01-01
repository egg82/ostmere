// The released front page (src/door/door.ts): what it lists for a new browser, for one with a game and for an account with old
// games alone, and what Begin and Continue do. A look at the game asks /api/town/glance only, so it moves nothing.
import { ApiFailure, type GameApi } from "../src/api/api";
import type { Me, SaveInfo } from "../src/api/types";
import type { Straight } from "../src/app/straight";
import { wireDoor } from "../src/door/door";
import { NEW_ACCOUNT, NEW_SETTINGS } from "../src/game/account/keeps";
import { fixtureContent } from "../fixtures/content";
import { Text, UI } from "../src/game/page/text";
import { FakeEl, FakeEvent, fakeDocument, install } from "./fake-dom";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const IDS = ["begin", "sub", "old-notice", "have", "keep", "limited", "away", "framed", "framed-link", "stage",
  "join-said", "join-code-form", "join-code", "join-words-form", "join-words", "have-code", "join-ask", "join-ask-bring",
  "join-ask-words", "join-ask-both", "join-yes", "join-no", "join-over", "join-stay", "join-left", "join-left-new",
  "join-left-words", "join-left-had", "join-left-go"];
const HIDDEN = ["begin", "old-notice", "have", "limited", "away", "framed"];   // as index.html starts them

interface Asked { calls: string[]; went: number }
interface World {
  me: Me;
  /** What the server holds: the glance, and whether this browser keeps the cookie a new game signs it in with. */
  town: { town: string; goal_text: string | null } | null;
  begins?: number;
  keeps?: boolean;
  straight?: boolean;
  join?: string;
  /** How the glance fails, when it does. */
  unread?: [number, string];
}

const old: SaveInfo = { save_id: 4, number: 1, decisions: 9, game_time: 50, ended_at: null, started_at: "2026-10-17T09:00:00Z", played_at: "2026-10-17T09:00:00Z", camp_level: 2 };
const account: Me["account"] = { presentation: NEW_ACCOUNT, settings: NEW_SETTINGS, has_words: false, words_due: false };
const NEW: Me = { account: null, saves: [], max_saves: 5, kept_days: 30 };
const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i++) await new Promise((r) => { setTimeout(r, 0); });
}

async function open(world: World): Promise<{ asked: Asked; el: (id: string) => FakeEl }> {
  fakeDocument.body = new FakeEl("body");
  const nodes = new Map<string, FakeEl>();
  for (const id of IDS) {
    const tag = id === "begin" ? "button" : id === "framed-link" ? "a" : "div";
    const node = fakeDocument.createElement(tag);
    node.setAttribute("id", id);
    node.hidden = HIDDEN.includes(id);
    fakeDocument.body.append(node);
    nodes.set(id, node);
  }
  const el = (id: string): FakeEl => nodes.get(id) as FakeEl;
  el("begin").textContent = "Begin";
  el("begin").dataset["continue"] = "Continue";
  const asked: Asked = { calls: [], went: 0 };
  let town = world.town;
  let signedIn = world.me.account !== null;
  Object.assign(globalThis, { HTMLButtonElement: FakeEl, HTMLAnchorElement: FakeEl, HTMLFormElement: FakeEl, HTMLInputElement: FakeEl, HTMLDetailsElement: FakeEl, fetch: (url: string) => {
    asked.calls.push(url);
    if (url === "/api/town/glance") {
      if (world.unread) return Promise.resolve(json({ code: world.unread[1], message: "" }, world.unread[0]));
      if (!signedIn) return Promise.resolve(json({ code: "no_account", message: "" }, 401));
      return Promise.resolve(town ? json(town) : json({ code: "not_found", message: "" }, 404));
    }
    if (url === "/api/town") {
      if (world.begins) return Promise.resolve(json({ code: "rate_limited", message: "" }, world.begins));
      town = { town: "Somewhere", goal_text: null };
      signedIn = world.keeps !== false;
      return Promise.resolve(json({ kind: "view", view: { own_words: [] } }));
    }
    return Promise.resolve(new Response("", { status: 404 }));   // no scene art
  } });
  const api: Pick<GameApi, "me" | "content" | "join"> = { me: () => Promise.resolve(world.me), content: () => Promise.resolve(fixtureContent),
    join: () => Promise.reject(new ApiFailure("confirm_merge", "")) };
  const straight: Straight = { get: () => world.straight === true, set: () => undefined };
  void wireDoor(api as GameApi, world.join ?? null, { straight, go: () => { asked.went += 1; } });
  await settle();
  return { asked, el };
}

const shown = (el: (id: string) => FakeEl) => ({ begin: el("begin").hidden ? null : el("begin").textContent,
  sub: el("sub").hidden ? null : el("sub").textContent, notice: !el("old-notice").hidden, join: !el("have").hidden });
const first = new Text(fixtureContent).get(UI.frontFirst);
const townCalls = (a: Asked) => a.calls.filter((u) => u.startsWith("/api/town"));

{  // a new browser: today's page, and nothing is asked about a game it can't have
  const { asked, el } = await open({ me: NEW, town: null });
  expect("new browser", shown(el), { begin: "Begin", sub: first, notice: false, join: true });
  expect("new browser asks of no game", townCalls(asked), []);
  el("begin").click();
  await settle();
  expect("Begin makes the game and leaves for it", [townCalls(asked), asked.went], [["/api/town", "/api/town/glance"], 1]);
}
{  // a game: one line, Continue, and only a glance
  const { asked, el } = await open({ me: { ...NEW, account }, town: { town: "Somewhere", goal_text: "Do the thing." } });
  expect("a game", shown(el), { begin: "Continue", sub: "Somewhere · Do the thing.", notice: false, join: false });
  expect("a game is glanced at", townCalls(asked), ["/api/town/glance"]);
  el("begin").click();
  await settle();
  expect("Continue leaves and begins nothing", [townCalls(asked), asked.went], [["/api/town/glance"], 1]);
}
{  // no goal: the name alone
  const { el } = await open({ me: { ...NEW, account }, town: { town: "Somewhere", goal_text: null } });
  expect("no goal", el("sub").textContent, "Somewhere");
}
{  // old games and no new one: the notice, Begin, and joining still offered
  const { asked, el } = await open({ me: { ...NEW, account, saves: [old] }, town: null });
  expect("old games alone", shown(el), { begin: "Begin", sub: null, notice: true, join: true });
  expect("nothing old is opened", asked.calls.filter((u) => u.startsWith("/api/saves")), []);
}
{  // old games and a new one: the new one's line, no notice
  const { el } = await open({ me: { ...NEW, account, saves: [old] }, town: { town: "Somewhere", goal_text: null } });
  expect("both", shown(el), { begin: "Continue", sub: "Somewhere", notice: false, join: false });
}
{  // "skip the front page": straight in with a game, never without one
  expect("straight, a game", (await open({ me: { ...NEW, account }, town: { town: "S", goal_text: null }, straight: true })).asked.went, 1);
  expect("straight, old games alone", (await open({ me: { ...NEW, account, saves: [old] }, town: null, straight: true })).asked.went, 0);
}
{  // a join link keeps the page, its code waiting, even with a game and the choice on
  const { asked, el } = await open({ me: { ...NEW, account }, town: { town: "S", goal_text: null }, straight: true, join: "ABCD-EFGH" });
  expect("join link", [asked.went, el("have").hidden, el("join-code").value], [0, false, "ABCD-EFGH"]);
}
{  // Begin refused for now
  const { asked, el } = await open({ me: NEW, town: null, begins: 429 });
  el("begin").click();
  await settle();
  expect("limited", [el("limited").hidden, el("away").hidden, el("begin").disabled, asked.went], [false, true, false, 0]);
}
{  // a frame that keeps no cookie: the game is made once, the page says so, and there is no second press
  const { asked, el } = await open({ me: NEW, town: null, keeps: false });
  el("begin").click();
  await settle();
  expect("not kept", [el("framed").hidden, el("begin").hidden, asked.went], [false, true, 0]);
}
{  // a game that can't be read: Continue without its line, asked once
  const { asked, el } = await open({ me: { ...NEW, account }, town: null, unread: [500, "server_error"] });
  expect("unread", shown(el), { begin: "Continue", sub: null, notice: false, join: false });
  expect("unread is asked once", townCalls(asked), ["/api/town/glance"]);
}
{  // the server away for a moment: asked again, and no button until it answers
  const world: World = { me: { ...NEW, account }, town: { town: "Somewhere", goal_text: null }, unread: [503, "save_unavailable"] };
  const { asked, el } = await open(world);
  expect("away, no button yet", el("begin").hidden, true);
  delete world.unread;
  await new Promise((r) => { setTimeout(r, 1100); });
  await settle();
  expect("away, asked again", [shown(el).begin, townCalls(asked).length], ["Continue", 2]);
}
{  // the released page's join boxes ask before this browser's game goes anywhere
  const { el } = await open({ me: { ...NEW, account }, town: { town: "S", goal_text: null }, join: "ABCD-EFGH" });
  el("join-code-form").dispatchEvent(new FakeEvent("submit"));
  await settle();
  expect("asked", [el("join-ask").hidden, el("begin").hidden], [false, true]);
}
