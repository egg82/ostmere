// The press sounds (SC87), on the page's own buttons: what each press sounds, and when a job's end does. No test hears, so
// a wrong one would go unnoticed.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { pageSound } from "../../../src/reset/sound/sound";
import { FakeEvent, fakeDocument } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";
import { at, row, send, tap, type Card } from "../work/tiles";

const PRESSES: Wire["Press"][] = ["press", "refused", "done", "skill:cooking"].map((press) => ({ press, recordings: [press] }));
const base = payload<Wire["Shown"]>("thirty_cards").view;
const LINE: Partial<Card> = { group: "every_day", one_tap: null, queue_as: "run", work: 300, mixable: true, press: "skill:cooking" };
const made = at([LINE, { ...LINE, press: null }], { days: [{ ...base.days[0]!, owner: "player", job: null, rule_on: null }], presses: PRESSES });
const view: Wire["View"] = { ...made, cards: made.cards.map((c) => ({ ...c, times: 0 })) };

const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.act = async () => ({ kind: "view", view }) as Wire["Shown"];
});

const heard: string[] = [];
const node = () => ({ connect: () => undefined });
const param = () => ({ value: 1, cancelScheduledValues: () => undefined, setValueAtTime: () => undefined, linearRampToValueAtTime: () => undefined });
class Context {
  state = "running";
  currentTime = 0;
  destination = null;
  createGain = () => ({ ...node(), gain: param() });
  createBufferSource = () => {
    const source = { ...node(), buffer: "", loop: false, playbackRate: { value: 1 }, start: () => { heard.push(source.buffer); } };
    return source;
  };
  decodeAudioData = async (bytes: ArrayBuffer) => new TextDecoder().decode(bytes);
  resume = async () => undefined;
  suspend = async () => undefined;
}
const stored = new Map<string, string>();
Object.assign(globalThis, {
  AudioContext: Context, addEventListener: () => undefined,
  localStorage: { getItem: (k: string) => stored.get(k) ?? null, setItem: (k: string, v: string) => { stored.set(k, v); }, removeItem: (k: string) => { stored.delete(k); } },
  fetch: async (url: string) => ({ ok: true, arrayBuffer: async () => new TextEncoder().encode(url.replace(/.*\/|\.ogg/g, "")).buffer }),
});
pageSound(p.held);
const draw = async (next: Wire["View"]) => { send(p, next); await wait(20); };
await draw(view);
/** What is heard of what is done, once it has had its time. */
async function sounds(does: () => unknown): Promise<string> {
  heard.length = 0;
  await does();
  await wait(20);
  return heard.join(" ");
}
const click = (selector: string) => () => p.root.querySelector(selector)!.click();

await sounds(() => tap(p, "x0"));   // lets sound start
assert.equal(await sounds(() => tap(p, "x0")), "skill:cooking", "a start");
assert.equal(await sounds(() => tap(p, "x1")), "press", "a start of a job whose skill has none");
assert.equal(await sounds(() => row(p, "x0").querySelector(".card-queue")!.click()), "skill:cooking", "into Next");
assert.equal(await sounds(() => row(p, "x0").querySelector(".card-more")!.click()), "", "a tile opens");
assert.equal(await sounds(() => document.querySelector<HTMLElement>(".card-sheet .sheet-actions button")!.click()), "", "closes");
assert.equal(await sounds(click("[data-tab]")), "", "a page opens");
const other = document.createElement("button");
document.body.append(other);
assert.equal(await sounds(() => other.click()), "press", "any other button");
other.setAttribute("aria-expanded", "false");
assert.equal(await sounds(() => other.click()), "", "one that opens, by what it says of itself");
other.setAttribute("aria-disabled", "true");
assert.equal(await sounds(() => other.click()), "refused", "a greyed one");

const inHand = (card: string, more: Partial<Wire["View"]["days"][number]> = {}): Wire["View"] => ({ ...view, days: [{ ...view.days[0]!, job: card, ...more }] });
const over: Wire["View"] = { ...view, cards: view.cards.map((c) => ({ ...c, times: 1 })) };
await draw(inHand("x0"));
assert.equal(await sounds(() => draw(over)), "done", "a job of the player's own, once for two cards counted at once");
await draw(view);
assert.equal(await sounds(() => draw(over)), "", "a round of a mix");
await draw(inHand("x0", { rule_on: 0 }));
assert.equal(await sounds(() => draw(over)), "", "a rule's job");
await draw(inHand("x0"));
const hide = (hidden: boolean) => { Object.assign(fakeDocument, { hidden }); fakeDocument.fire(new FakeEvent("visibilitychange"), false); };
hide(true);
await draw(over);
hide(false);
assert.equal(await sounds(() => draw(over)), "", "ended while the page was hidden");
stored.set("ashfall.sound", "0");
assert.equal(await sounds(() => other.click()), "", "Sound off");
Object.assign(fakeDocument, { hidden: undefined });
