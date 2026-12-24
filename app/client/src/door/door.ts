// The front page once the new game is released (src/front.ts): today's page and stage, with one line for this browser's
// game, or the notice for an account that has old games alone. Begin and Continue lead to the game's page, /play.
import { ApiFailure, request, retryable, type GameApi } from "../api/api";
import type { Me } from "../api/types";
import type { Wire } from "../api/reset";
import type { Straight } from "../app/straight";
import { Text, UI } from "../game/page/text";
import { Served } from "../reset/shell/served";
import { cardLanes } from "../scene/conditions";
import { noteBegin } from "../telemetry";
import { checkChoice } from "../ui/front/straightchoice";
import { glimpse } from "../ui/front/glimpse";
import { Pictures } from "../ui/front/pictures";
import { showFramed, whoAmI, wireHave } from "./have";
import { joinBox } from "./joinbox";

export interface DoorSteps {
  straight: Straight;
  /** Leaves for the game's page. */
  go(): void;
}

/** A game the server has and can't tell of just now. */
type Unread = "unread";

/** This browser's game in brief, null when it has none. Asking moves nothing and counts no visit. */
async function glance(): Promise<Wire["Glance"] | Unread | null> {
  for (let wait = 1000; ; wait = Math.min(wait * 2, 30000)) {
    try {
      return await (await request("/api/town/glance", {})).json() as Wire["Glance"];
    } catch (e) {
      if (e instanceof ApiFailure && (e.code === "no_account" || e.code === "not_found")) return null;
      if (!retryable(e)) return "unread";
      await new Promise((r) => setTimeout(r, wait));
    }
  }
}

const by = (id: string): HTMLElement => {
  const node = document.getElementById(id);
  if (!node) throw new Error(`index.html has no #${id}`);
  return node;
};

export async function wireDoor(api: GameApi, join: string | null, { straight, go }: DoorSteps): Promise<void> {
  const me = await whoAmI(api);
  const game = me?.account ? await glance() : null;
  if (game && join === null && straight.get()) { go(); return; }
  const begin = by("begin") as HTMLButtonElement;
  if (game) begin.textContent = begin.dataset["continue"] ?? "";
  begin.addEventListener("click", () => { void (game ? go() : make(begin, go)); });
  begin.hidden = false;
  if (!game || join !== null) wireHave(api, join, joinBox(api));
  void dressDoor(api, me, game, straight);
}

async function make(begin: HTMLButtonElement, go: () => void): Promise<void> {
  begin.disabled = true;
  by("limited").hidden = by("away").hidden = true;
  noteBegin();
  try {
    await new Served().begin(new Date());
    if (await glance()) { go(); return; }
    begin.hidden = true;   // made, and this browser didn't keep it: another press would make another
    by("have").hidden = true;
    showFramed();
  } catch (e) {
    by(e instanceof ApiFailure && e.code === "rate_limited" ? "limited" : "away").hidden = false;
    begin.disabled = false;
  }
}

async function dressDoor(api: GameApi, me: Me | null, game: Wire["Glance"] | Unread | null, straight: Straight): Promise<void> {
  const old = !game && (me?.saves.length ?? 0) > 0;
  by("old-notice").hidden = !old;
  by("sub").hidden = old || game === "unread";
  if (game && game !== "unread") by("sub").textContent = game.goal_text ? `${game.town} · ${game.goal_text}` : game.town;
  const content = await api.content();
  const text = new Text(content);
  if (game) {
    const choice = checkChoice(text.get(UI.gameStraight), straight, "front-keep", "");
    by("keep").replaceChildren(choice.root);
    choice.show();
  } else if (!old) by("sub").textContent = text.get(UI.frontFirst);
  const pictures = await Pictures.open(content.scales.quantity_per_item, cardLanes(content));
  glimpse(by("stage"), by("ledger"), pictures, text, content);
}
