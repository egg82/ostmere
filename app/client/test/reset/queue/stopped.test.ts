// A mix that has stopped stands in Next as it did, and its row says why; once it runs again the row says only what ends it.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day").view;
const retired = { id: base.cards[1]!.card, name: base.cards[1]!.name, heir: { id: base.cards[2]!.card, name: base.cards[2]!.name } };

const up = async (stopped: boolean): Promise<Page> => page(["largest_mix"], (server) => {
  const opened = server.open.bind(server);
  server.open = async () => changed(await opened(), (v) => ({
    ...v,
    queued_on: null,
    mixes: v.mixes.map((m, i) => (i === 0 && stopped ? { ...m, retired } : m)),
    queued: [{ kind: "mix", mix: v.mixes[0]!.mix, name: v.mixes[0]!.name, until: { kind: "skill", skill: "s", name: "S", level: 2 }, cant_start: false, job: null, lacks: [], held: null }],
  }));
});
const said = (p: Page): string => p.root.querySelector(".tq-queue-list")!.querySelector(".tq-row small")!.textContent;
const why = `${retired.name} is over, so this mix has stopped. ${retired.heir.name} takes its place.`;

assert.equal(said(await up(true)).includes(why), true);
assert.equal(said(await up(false)).includes(why), false);
