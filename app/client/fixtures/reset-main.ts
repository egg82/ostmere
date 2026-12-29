// FIXTURE entry, never shipped (node build.mjs --fixtures build-dev): the new game's page on payloads of fixtures/reset, opened as
// reset.html#open=scene_taps&then=scene_day,close_end. `open` is a file's name; each scene that ends or answer given brings the next of
// `then`. `drop=1` leaves the first thing asked for unanswered. `part=changeable` stands in for a place's page, with the answers on it that can still be changed.
import { follow } from "../src/prefs/page";
import { start } from "../src/reset/index";
import type { Wire } from "../src/api/reset";
import { changing, decidedRow } from "../src/reset/questions/changeable";
import type { ScreenRow } from "../src/reset/shell/screen";
import { fixtureAccount } from "./reset-account";
import { fixtureArt } from "./reset-art";
import { fixtureServer, type Payload } from "./reset-server";

const load = async <T extends Payload>(name: string): Promise<T> => {
  const got = await fetch(`payloads/${name}.json`);
  if (!got.ok) throw new Error(`no payload ${name} in fixtures/reset`);
  return await got.json() as T;
};
const hash = new URLSearchParams(location.hash.slice(1));
const names = [hash.get("open") ?? "quiet", ...(hash.get("then") ?? "").split(",").filter((n) => n !== "")];
addEventListener("hashchange", () => location.reload());

const server = fixtureServer(await Promise.all(names.map((n) => load(n))), await load<Wire["Shown"]>("quiet"));
let drop = Number(hash.get("drop") ?? 0);
const act = server.act;
server.act = (request) => (drop-- > 0 ? Promise.reject(new Error("no answer")) : act(request));
// `slow=800` makes each party's odds take that long, and `lost=1` leaves the first of them unanswered
const slow = Number(hash.get("slow") ?? 0);
let lost = Number(hash.get("lost") ?? 0);
const party = server.party;
server.party = async (request) => {
  await new Promise((done) => { setTimeout(done, slow); });
  return lost-- > 0 ? Promise.reject(new Error("no answer")) : party(request);
};
Object.assign(window, { asked: server.asked });   // for a script that drives the page
const root = document.getElementById("page");
if (!root) throw new Error("reset.html has no #page");
const part: ScreenRow = {
  id: "part", when: () => true, make: (ctx) => {
    const node = document.createElement("main");
    return { node, draw: (view) => node.replaceChildren(...view.changeable.map((c) => decidedRow(ctx, changing(view, c)))) };
  },
};
follow();
await start(root, server, fixtureArt, hash.get("part") === "changeable" ? [part] : [], fixtureAccount());
