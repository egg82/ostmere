// A server for the fixture page and the tests: it answers with payloads of fixtures/reset, one after another.
import type { Action } from "../src/reset/shell/actions";
import type { Reply, Server } from "../src/reset/shell/server";
import type { Wire } from "../src/api/reset";

const CATCHING_UP_MS = 4000;

export type Payload = Reply | Wire["PartyShown"] | Wire["Preview"];

export interface FixtureServer extends Server {
  /** Every action asked for, and the count it was made against. */
  readonly asked: { after: number; action: Action }[];
  /** Every card reported as looked at. */
  readonly looked: string[];
}

/** Opens `payloads[0]`. Each scene reported moves to the next of them, and after the last to `quiet`. A payload that is a
 * refusal, a party or a preview is what is answered to one, over `quiet`; a refusal after a view is answered over that view. */
export function fixtureServer(payloads: Payload[], quiet: Wire["Shown"]): FixtureServer {
  const asked: FixtureServer["asked"] = [];
  const looked: string[] = [];
  const first = payloads[0] ?? quiet;
  const waiting = payloads.slice(1).filter((p) => p.kind !== "refused");
  let now: Reply = first.kind === "view" || first.kind === "catching_up" ? first : quiet;
  let actions = now.kind === "view" ? now.view.actions : 0;
  /** The last answer was that it is still catching up: the next one takes its time, so that can be looked at. */
  let caughtUp = false;
  const refused = payloads.find((p) => p.kind === "refused") ?? null;
  const counted = (reply: Reply): Reply => (reply.kind === "view" ? { ...reply, view: { ...reply.view, actions } } : reply);
  return {
    asked, looked,
    open: () => {
      const got = counted(now);
      const wait = caughtUp ? CATCHING_UP_MS : 0;
      caughtUp = got.kind === "catching_up";
      if (caughtUp) now = quiet;
      return new Promise((resolve) => { setTimeout(() => resolve(got), wait); });
    },
    act: (request) => {
      asked.push(request);
      if (refused) return Promise.resolve(refused);
      actions += 1;
      if (request.action.kind === "scene_shown") {
        const next = waiting.shift();
        now = next?.kind === "view" ? next : quiet;
      }
      return Promise.resolve(counted(now));
    },
    party: () => (first.kind === "party" ? Promise.resolve(first) : Promise.reject(new Error("open party.json to be answered one"))),
    preview: () => (first.kind === "preview" ? Promise.resolve(first) : Promise.reject(new Error("open preview.json to be answered one"))),
    look: (request) => { looked.push(...request.card_ids); return Promise.resolve(); },
  };
}
