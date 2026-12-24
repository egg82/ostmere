// Joining from the released front page (src/door/joinbox.ts): what each answer of a join shows, and that a game is moved
// or left behind only after the player's own answer.
import { ApiFailure, type GameApi } from "../src/api/api";
import type { JoinWay, Joined, MergeSummary } from "../src/api/types";
import { wireHave } from "../src/door/have";
import { joinBox } from "../src/door/joinbox";
import { Text, UI } from "../src/game/page/text";
import { fixtureContent } from "../fixtures/content";
import { FakeEl, FakeEvent, fakeDocument, install } from "./fake-dom";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const IDS = ["begin", "sub", "keep", "have", "have-code", "join-said", "join-code-form", "join-code", "join-words-form",
  "join-words", "join-ask", "join-ask-bring", "join-ask-words", "join-ask-both", "join-yes", "join-no", "join-over",
  "join-stay", "join-left", "join-left-new", "join-left-words", "join-left-had", "join-left-go"];

async function settle(): Promise<void> {
  for (let i = 0; i < 20; i++) await new Promise((r) => { setTimeout(r, 0); });
}

const merge = (wordsReplaced: boolean): MergeSummary => ({ here: 0, there: 0, there_newest_game_time: null, max_saves: 5, words_replaced: wordsReplaced });
const refused = (code: ConstructorParameters<typeof ApiFailure>[0], words = false): ApiFailure => new ApiFailure(code, "", null, null, merge(words));
const joined = (words?: string | null): Joined => ({ moved: 0, kept: words === undefined ? null : { saves: 0, words, label: "Ostmere" } }) as Joined;

/** A front page with `answers` as the server's, one per join, a join link's code already in its box. */
async function open(...answers: (Joined | ApiFailure)[]) {
  fakeDocument.body = new FakeEl("body");
  const nodes = new Map<string, FakeEl>();
  for (const id of IDS) {
    const node = fakeDocument.createElement("div");
    node.setAttribute("id", id);
    node.hidden = ["join-said", "join-ask", "join-left"].includes(id);
    fakeDocument.body.append(node);
    nodes.set(id, node);
  }
  const el = (id: string): FakeEl => nodes.get(id) as FakeEl;
  const sent: string[] = [];
  const page = { reloads: 0 };
  Object.assign(globalThis, { HTMLButtonElement: FakeEl, HTMLFormElement: FakeEl, HTMLInputElement: FakeEl, HTMLDetailsElement: FakeEl,
    location: { reload: () => { page.reloads += 1; } } });
  const api: Pick<GameApi, "content" | "join"> = { content: () => Promise.resolve(fixtureContent), join: (typed: string, way: JoinWay) => {
    sent.push(`${way} ${typed}`);
    const next = answers.shift();
    return next instanceof ApiFailure || next === undefined ? Promise.reject(next) : Promise.resolve(next);
  } };
  wireHave(api as GameApi, "ABCD-EFGH", joinBox(api as GameApi));
  const submit = async (): Promise<void> => { el("join-code-form").dispatchEvent(new FakeEvent("submit")); await settle(); };
  const press = async (id: string): Promise<void> => { el(id).click(); await settle(); };
  const up = (...ids: string[]): string[] => ids.filter((id) => !el(id).hidden);
  return { el, sent, page, submit, press, up };
}

const ASK = ["join-ask-bring", "join-ask-words", "join-ask-both", "join-yes", "join-no", "join-over", "join-stay"];
const BOXES = ["begin", "keep", "have"];
const text = new Text(fixtureContent);

{  // a join link by itself sends nothing
  const { sent, el } = await open();
  await settle();
  expect("a link waits", [sent, el("join-code").value], [[], "ABCD-EFGH"]);
}
{  // nothing to ask: in, and the page loads again
  const { submit, sent, page } = await open(joined());
  await submit();
  expect("plain join", [sent, page.reloads], [["plain ABCD-EFGH"], 1]);
}
for (const [code, key] of [["no_such_code", UI.joinNone], ["rate_limited", UI.joinLimited], ["network", UI.devicesAway]] as const) {
  const { submit, el, up } = await open(refused(code));
  await submit();
  expect(`${code}: its line, the boxes stay`, [el("join-said").textContent, up(...BOXES, "join-said", "join-ask").length],
    [text.fill(key, { minutes: String(Math.floor(fixtureContent.transfer_code_s / 60)), max: "5" }), 4]);
}
{  // a game here and none there: asked, and moved only on Join
  const { submit, press, up, sent, page } = await open(refused("confirm_merge"), joined());
  await submit();
  expect("bring question", up(...ASK), ["join-ask-bring", "join-yes", "join-no"]);
  expect("the page is put away", up(...BOXES), []);
  expect("nothing moved yet", sent, ["plain ABCD-EFGH"]);
  await press("join-yes");
  expect("Join moves", [sent[1], page.reloads], ["move ABCD-EFGH", 1]);
}
{  // words that would stop are said, and Cancel sends nothing
  const { submit, press, up, sent } = await open(refused("confirm_merge", true));
  await submit();
  expect("words replaced", up(...ASK), ["join-ask-bring", "join-ask-words", "join-yes", "join-no"]);
  await press("join-no");
  expect("Cancel", [sent.length, up(...BOXES, "join-ask")], [1, BOXES]);
}
{  // a second send while the question stands is not a join
  const { submit, sent } = await open(refused("confirm_merge"), joined());
  await submit();
  await submit();
  expect("one question, one send", sent.length, 1);
}
for (const [words, shownIds, what] of [["a-b-c-d", ["join-left-new", "join-left-words"], "a-b-c-d"], [null, ["join-left-had"], ""]] as const) {
  const { submit, press, up, sent, page, el } = await open(refused("too_many_saves"), joined(words));
  await submit();
  expect("both question", up(...ASK), ["join-ask-both", "join-over", "join-stay"]);
  await press("join-over");
  expect("goes over with keep", sent[1], "keep ABCD-EFGH");
  expect("what was left", [up("join-left", "join-ask", ...BOXES), up("join-left-new", "join-left-words", "join-left-had"), el("join-left-words").textContent],
    [["join-left"], shownIds, what]);
  expect("waits for Continue", page.reloads, 0);
  await press("join-left-go");
  expect("Continue loads again", page.reloads, 1);
}
{  // Stay here leaves both games where they are
  const { submit, press, up, sent } = await open(refused("too_many_saves"));
  await submit();
  await press("join-stay");
  expect("Stay here", [sent.length, up(...BOXES, "join-ask")], [1, BOXES]);
}
{  // the answer fails: its line, and the boxes again
  const { submit, press, up, el } = await open(refused("confirm_merge"), refused("network"));
  await submit();
  await press("join-yes");
  expect("answer failed", [up(...BOXES, "join-ask"), el("join-said").textContent !== ""], [BOXES, true]);
}
