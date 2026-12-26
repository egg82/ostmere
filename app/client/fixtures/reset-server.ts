// A server for the fixture page and the tests: it answers with payloads of fixtures/reset, one after another.
import type { Action } from "../src/reset/shell/actions";
import type { Reply, Server } from "../src/reset/shell/server";
import type { Wire } from "../src/api/reset";
import { partyOf } from "./reset-party";

const CATCHING_UP_MS = 4000;

export type Payload = Reply | Wire["PartyShown"] | Wire["Preview"] | Wire["BookShown"] | Wire["DayShown"];

export interface FixtureServer extends Server {
  /** Every action asked for, and the count it was made against. */
  readonly asked: { after: number; action: Action }[];
  /** The Book's words of each time it was asked for, by their revision. */
  readonly books: string[];
  /** The days asked for, by their page. */
  readonly days: string[];
  /** Every card, screen, place, store and page of the Book reported as looked at, and every note dismissed. */
  readonly looked: string[];
  /** Everybody the town's picture was reported to draw. */
  readonly met: string[];
  /** The words sent to the maker. */
  readonly sent: string[];
}

/** Opens `payloads[0]`. Each scene reported, and each answer given, moves to the next of them, and after the last to `quiet`. A party
 * sent or a setting changed moves on too, while there is a next one. A refusal next in line
 * is the answer to whatever is asked, and its view is the save from then on. A payload that is a refusal, a party or a preview
 * is what is answered to one, over `quiet`. The Book's words are those of `payloads` with the view's revision, or an empty Book. */
export function fixtureServer(payloads: Payload[], quiet: Wire["Shown"]): FixtureServer {
  const asked: FixtureServer["asked"] = [];
  const looked: string[] = [], met: string[] = [], books: string[] = [], days: string[] = [], sent: string[] = [];
  const first = payloads[0] ?? quiet;
  const waiting = payloads.slice(1).filter((p) => p.kind !== "preview" && p.kind !== "book" && p.kind !== "day");
  let now: Reply = first.kind === "view" || first.kind === "catching_up" ? first : quiet;
  let actions = now.kind === "view" ? now.view.actions : 0;
  /** The last answer was that it is still catching up: the next one takes its time, so that can be looked at. */
  let caughtUp = false;
  const forecast = payloads.find((p) => p.kind === "preview") ?? null;
  const refused = first.kind === "refused" ? first : null;
  const counted = (reply: Reply): Reply => (reply.kind === "view" ? { ...reply, view: { ...reply.view, actions } } : reply);
  return {
    asked, looked, met, books, days, sent,
    feedback: (text) => { sent.push(text); return Promise.resolve(); },
    credits: () => Promise.resolve({ credits: [{ name: "Made-up Maker", licence: "CC BY 4.0" }] }),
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
      const next = waiting[0];
      if (next?.kind === "refused") {
        waiting.shift();
        if (next.view) now = { kind: "view", view: { ...next.view, actions } };
        return Promise.resolve({ ...next, view: next.view && { ...next.view, actions } });
      }
      actions += 1;
      if (now.kind === "view") now = { ...now, view: mixed(now.view, request.action) };
      if (request.action.kind === "scene_shown" || request.action.kind === "answer") {
        waiting.shift();
        now = next?.kind === "view" ? next : quiet;
      } else if (next?.kind === "view" && (request.action.kind === "send" || request.action.kind === "change_setting")) {
        waiting.shift();
        now = next;
      }
      return Promise.resolve(counted(now));
    },
    party: ({ card, person_ids }) => {
      if (first.kind === "party") return Promise.resolve(first);
      if (now.kind !== "view") return Promise.reject(new Error("there is no view to ask of"));
      return Promise.resolve({ kind: "party", party: partyOf(now.view, card, person_ids) });
    },
    preview: () => (forecast ? Promise.resolve(forecast) : Promise.reject(new Error("open preview.json, or name it in `then`, to be answered one"))),
    times: ({ card, trying }) => {
      if (forecast?.kind !== "preview") return Promise.reject(new Error("open preview.json, or name it in `then`, to be answered one"));
      const lands = forecast.landings.find((l) => l.card === card);
      return Promise.resolve({ kind: "times" as const, times: trying.map(() => (lands ? { lands_at: lands.lands_at, until_at: forecast.until_at } : null)) });
    },
    book: () => {
      const revision = now.kind === "view" ? now.view.book.revision : "";
      books.push(revision);
      const got = payloads.find((p) => p.kind === "book" && p.revision === revision);
      return Promise.resolve(got?.kind === "book" ? got : { kind: "book", revision, chapters: [] });
    },
    day: ({ page_id }) => {
      days.push(page_id);
      const got = payloads.find((p) => p.kind === "day" && p.page_id === page_id);
      return Promise.resolve(got?.kind === "day" ? got : { kind: "day", page_id, said: [] });
    },
    look: (request) => { looked.push(...request.card_ids, ...request.other_ids, ...request.note_ids, ...request.page_ids, ...request.end_ids ?? []); met.push(...request.people_ids); return Promise.resolve(); },
  };
}

/** The view with a mix saved or chosen, as the real server would answer. The numbers stay as they are. */
function mixed(view: Wire["View"], action: Action): Wire["View"] {
  if (action.kind === "run_mix") return { ...view, days: view.days.map((d) => (d.owner === action.owner ? { ...d, active: action.mix, running: action.mix } : d)) };
  if (action.kind === "delete_mix") {
    const gone = (id: string | null): string | null => (id === action.mix ? null : id);
    return {
      ...view, mixes: view.mixes.filter((m) => m.mix !== action.mix),
      days: view.days.map((d) => ({ ...d, active: gone(d.active), running: gone(d.running), rules: d.rules.filter((r) => r.kind === "tap" || r.mix !== action.mix) })),
    };
  }
  if (action.kind !== "save_mix") return view;
  const old = view.mixes.find((m) => m.mix === action.mix);
  const saved = { mix: action.mix, name: action.name ?? old?.name ?? action.mix, retired: null, parts: action.parts.map((p) => (p.kind === "mix" ? p
    : { ...p, name: view.cards.find((c) => c.card === p.card)?.name ?? "", finished: false })) };
  return { ...view, mixes: old ? view.mixes.map((m) => (m === old ? saved : m)) : [...view.mixes, saved] };
}
