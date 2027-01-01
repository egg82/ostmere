// The Server over HTTP: the new game's routes under /api/town (app/ashfall_app/api/game/routes.py).
import { ApiFailure, request, retryable } from "../../api/api";
import type { Wire } from "../../api/reset";
import type { Reply, Server } from "./server";

async function post(path: string, body: unknown, headers: Record<string, string> = {}): Promise<Response> {
  return request(`/api/town${path}`, { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body) });
}

async function ask<T>(path: string, body: unknown): Promise<T> {
  return (await post(path, body)).json() as Promise<T>;
}

/** How long an act that got no answer waits before it is sent again, where the server doesn't say (Retry-After). */
const AGAIN_MS = 1000;

export class Served implements Server {
  /** What has() or begin() was answered, which is the page's first open. */
  private first: Reply | null = null;
  /** The page has only just been opened: true until a view has come, so that one that is catching up still begins a visit. */
  private arriving = true;

  /** The fixed words that came last and the build that sent them. That build leaves them out from then on (api/game/routes.py, `_once`). */
  private words: { build: string; own: Wire["Word"][] } | null = null;

  /** Whether this browser has a game. Asking makes none. Rejects when no answer came. */
  async has(): Promise<boolean> {
    try {
      this.first = await this.arrive();
      return true;
    } catch (e) {
      if (e instanceof ApiFailure && (e.code === "no_account" || e.code === "not_found")) return false;
      throw e;
    }
  }

  /** `now` gives the time on the player's own clock: the town's first dawn is reckoned from it. */
  async begin(now: Date): Promise<void> {
    this.first = this.came(await this.reply("", { second_of_day: now.getHours() * 3600 + now.getMinutes() * 60 + now.getSeconds() }));
  }

  async open(): Promise<Reply> {
    const { first } = this;
    this.first = null;
    return first ?? this.arrive();
  }

  /** With no answer it is sent once more, the same: the server answers what it has done already as done (game/counts.py). */
  async act(sent: Wire["ActRequest"]): Promise<Reply> {
    try {
      return await this.reply("/act", sent);
    } catch (lost) {
      if (!retryable(lost)) throw lost;
      await new Promise((go) => { setTimeout(go, lost.retryAfterS === null ? AGAIN_MS : lost.retryAfterS * 1000); });
      return this.reply("/act", sent);
    }
  }

  party(sent: Wire["PartyRequest"]): ReturnType<Server["party"]> {
    return ask("/party", sent);
  }

  preview(sent: Wire["PreviewRequest"]): ReturnType<Server["preview"]> {
    return ask("/preview", sent);
  }

  times(sent: Wire["TimesRequest"]): ReturnType<Server["times"]> {
    return ask("/times", sent);
  }

  book(): ReturnType<Server["book"]> {
    return ask("/book", undefined);
  }

  day(sent: Wire["DayRequest"]): ReturnType<Server["day"]> {
    return ask("/day", sent);
  }

  async look(sent: Wire["LookRequest"]): Promise<void> {
    await post("/look", sent);
  }

  async feedback(text: string): Promise<void> {
    await request("/api/feedback", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
  }

  async credits(): ReturnType<Server["credits"]> {
    return (await request("/api/town/credits", {})).json() as ReturnType<Server["credits"]>;
  }

  private async arrive(): Promise<Reply> {
    return this.came(await this.reply("/open", { arriving: this.arriving }));
  }

  private async reply(path: string, body: unknown): Promise<Reply> {
    const answer = await post(path, body, this.words ? { "X-Ashfall-Words": this.words.build } : {});
    const got = await answer.json() as Reply, build = answer.headers.get("X-Ashfall-Build");
    const has = got.kind === "catching_up" ? got : got.view;
    if (has && has.own_words.length > 0) this.words = build === null ? null : { build, own: has.own_words };
    else if (has && this.words) has.own_words = this.words.own;
    return got;
  }

  private came(got: Reply): Reply {
    if (got.kind === "view") this.arriving = false;
    return got;
  }
}
