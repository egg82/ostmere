// The front page: the game's own camp on a stage, and a panel with the way in. A page load asks the server who this
// browser is (GET /api/me, which never makes an account). Without a save the stage shows a canned moment and Begin
// makes the save (and the account); under it, "I have a code" and "I have recovery words" join this browser to a game
// played elsewhere. With saves it lists them (ui/front/places.ts, beside the stage, or the Games button's sheet on a phone):
// the selected game's camp is the stage and Continue opens it (the save the tab's address names, #game=ID, else the
// newest), and selecting New game turns Continue into Begin. It is skipped, opening that save at once, when the address
// names a live save, when a join link came (its code waits in the game's "Another device" sheet), or when this device's
// "skip the front page" choice is on (app/straight.ts, set from the panel or the in-game Games sheet).
import type { GameApi } from "./api/api";
import type { Me, SaveInfo } from "./api/types";
import { browserStraight, type Straight } from "./app/straight";
import type { Session } from "./game/page/session";
import { play } from "./game";
import { noteBegin } from "./telemetry";
import { showFramed, wireHave, whoAmI } from "./door/have";
import { dress } from "./ui/front/frontdress";

/** What opens a game on the page: the game's own `play`, or a spy in a test. */
export type PlayGame = (...args: Parameters<typeof play>) => Pick<Session, "begin">;

export function wireBegin(api: GameApi, sceneManifest?: string, join: string | null = null, straight: Straight = browserStraight(), playGame: PlayGame = play): void {
  const begin = document.getElementById("begin");
  if (!(begin instanceof HTMLButtonElement)) return;
  const body = document.body.classList;
  const limitedLine = document.getElementById("limited");
  let session: Pick<Session, "begin"> | null = null;
  let me: Me | null = null;
  const front = (): void => {
    body.remove("playing", "instant");
    body.add("front");
    begin.disabled = false;
    begin.hidden = false;
  };
  const limited = (): void => {   // Begin refused for now: one plain line, and Begin stays to be tried later
    front();
    if (limitedLine) limitedLine.hidden = false;
  };
  const unkept = (): void => {   // a game that cannot be kept in this frame: say so, offer its own tab, make no other game
    body.remove("playing", "instant");
    body.add("front");
    begin.hidden = true;
    const have = document.getElementById("have");   // a join here meets the same refused cookie
    if (have) have.hidden = true;
    showFramed();
  };
  const start = (resume: number | null): void => {
    begin.disabled = true;
    if (limitedLine) limitedLine.hidden = true;
    noteBegin();
    body.add("playing");
    if (session) void session.begin();
    else session = playGame(api, document.body, { resume, limited, unkept, account: me?.account, join }, sceneManifest);
  };
  let resume: number | null = null;   // what the button opens: Continue's save, or (null) a new game
  begin.addEventListener("click", () => start(resume));
  void whoAmI(api).then((found) => {
    me = found;
    const saves = found?.saves ?? [];
    const chosen = entry(saves, location.hash, join !== null || straight.get());
    if (chosen.open) {
      body.add("playing", "instant");   // no front page flashes on the way in
      start(chosen.open.save_id);
      return;
    }
    front();
    if (!chosen.carryOn) wireHave(api, join);
    else resume = chosen.carryOn.save_id;
    void api.content().then((c) => {
      dress({ api, content: c, saves, max: found?.max_saves ?? saves.length, keptDays: found?.kept_days ?? 0, straight, carryOn: (id) => { resume = id; }, start });
    }, () => {
      if (chosen.carryOn) begin.textContent = begin.dataset["continue"] ?? begin.textContent;
    });
  });
}

/** Where a page load goes: `open` a save at once, or the front page, with `carryOn` the save its Continue opens
 * (none without saves). An address naming a live save, a join link and the device's choice all open at once. */
export function entry(saves: SaveInfo[], hash: string, straight: boolean): { open?: SaveInfo; carryOn?: SaveInfo } {
  const chosen = tabGame(saves, hash);
  if (chosen === undefined) return {};
  return straight || named(saves, hash) ? { open: chosen } : { carryOn: chosen };
}

function named(saves: SaveInfo[], hash: string): boolean {
  const m = /^#game=(\d+)$/.exec(hash);
  return m !== null && saves.some((s) => s.save_id === Number(m[1]));
}

/** The save the tab's address names (#game=ID) when the account still has it live, else the most recently played. */
export function tabGame(saves: SaveInfo[], hash = location.hash): SaveInfo | undefined {
  const named = /^#game=(\d+)$/.exec(hash);
  return saves.find((s) => named !== null && s.save_id === Number(named[1])) ?? saves[0];
}
