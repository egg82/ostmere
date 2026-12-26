// The editor over a server that counts actions as game/counts.py does, and loses or holds what the test says of its answers.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import type { Reply } from "../../../../src/reset/shell/server";
import { changed, page, wait, type Page } from "../../page";
import { all, one, press, save } from "../editor/helpers";

/** "lost": done, and the answer never comes. "never": it never arrives. "late": it arrives when the test says. */
type Fate = "lost" | "never" | "late";
type Act = Wire["ActRequest"];

export async function on(idle = false) {
  const fates: Fate[] = [], sent: Act[] = [], applied: string[] = [], held: Act[] = [];
  let act!: (request: Act) => Promise<Reply>, now!: () => Promise<Wire["View"]>;
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    const done = server.act.bind(server), open = server.open.bind(server), preview = server.preview.bind(server);
    const opened = async (): Promise<Reply> => {
      const got = await open();
      // no mix of the player's day is at work, so that its first save puts it there
      return idle && !applied.includes("run_mix") ? changed(got, (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, active: null })) })) : got;
    };
    now = async () => ((await opened()) as Wire["Shown"]).view;
    const stale = async (): Promise<Wire["Refused"]> => ({ kind: "refused", why: "stale", view: await now(), blocked: null, cannot_go: [] });
    let last = "";
    act = async (request) => {
      const count = (await now()).actions, mark = JSON.stringify(request.action);
      if (request.after === count) { await done(request); applied.push(request.action.kind); last = mark; return opened(); }
      return request.after === count - 1 && mark === last ? opened() : stale();
    };
    server.open = opened;
    server.preview = async (request) => (request.after === (await now()).actions ? preview(request) : stale());
    server.act = async (request) => {
      sent.push(request);
      const fate = fates.shift();
      if (fate === "late") held.push(request);
      if (fate === "lost") await act(request);
      if (fate) throw new Error("no answer");
      return act(request);
    };
  });
  press(all(p, ".th-edit")[0]!);
  await wait(10);
  return { p, fates, sent, applied, now: () => now(), arrive: () => act(held.shift()!), elsewhere: async (action: Act["action"]) => act({ after: (await now()).actions, action }) };
}

export const asks = (p: Page): boolean => !one(p, ".mix-twice").hidden;
export const says = (p: Page): string => (one(p, ".mt-under > .refused").hidden ? "" : one(p, ".mt-under > .refused").textContent);
export const saves = (p: Page): boolean => !save(p).hidden;
/** Nothing is asked or said, and Save is away, as after any save. */
export const settled = (p: Page): void => { assert.deepEqual([asks(p), says(p), saves(p)], [false, "", false]); };
