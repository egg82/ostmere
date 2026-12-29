// What the page asks about the account rather than the game (app/ashfall_app/api/player/device_routes.py, and GET /api/me). Served, it is
// today's httpApi.
import { ApiFailure, type GameApi } from "../../../api/api";
import type { WordId } from "../../shell/words";

export type AccountServer = Pick<GameApi, "me" | "makeCode" | "makeWords" | "devices" | "removeDevice">;

/** The same of a code or recovery words asked for, which are held to so many in a while. */
export const notMadeWord = (e: unknown): WordId => (e instanceof ApiFailure && e.code === "rate_limited" ? "make_limited" : refusedWord(e));

/** What the page says of an ask that was refused, or got no answer. */
export const refusedWord = (e: unknown): WordId => (e instanceof ApiFailure && e.code === "network" ? "no_answer" : "try_again");
