// What is tapped while an earlier action of the page has no answer waits here, in the order it was tapped, and is worked out from the
// view there is when its turn comes. The page shows it as done from the tap on. A change that isn't taken drops what waits behind it for the same button or list.
import type { Doing } from "../../work/doing";
import type { Action, Actions } from "../actions";
import type { View } from "../screen";
import type { Ask } from "./asked";

/** What a tap asks for, or null when there is nothing left to ask. */
export type Wish = (view: View) => Action | null;

interface Item { doing: Doing; wish: Wish; busy: Wish | undefined; ask: Ask }
interface Line { waiting: Item[]; sending: boolean }

/** One line for the page, whoever asks: what is made of a view is sent before the next one is made. */
const lines = new WeakMap<Actions, Line>();

/** `busy` is asked in place of one that is refused because the hands
 *  were taken meanwhile. */
export function wishes(actions: Actions, doing: Doing): (wish: Wish, busy?: Wish) => void {
  let line = lines.get(actions);
  if (!line) lines.set(actions, line = { waiting: [], sending: false });
  const mine = line;
  return (wish, busy) => {
    mine.waiting.push({ doing, wish, busy, ask: actions.ask(wish) });
    if (!mine.sending) void send(actions, mine);
  };
}

async function send(actions: Actions, line: Line): Promise<void> {
  line.sending = true;
  for (let next = line.waiting.shift(); next; next = line.waiting.shift()) {
    const { doing, busy } = next;
    // until nothing that was asked for is still out, whoever asked
    for (let last: Promise<unknown> | null = null; last !== actions.turn;) {
      last = actions.turn;
      await last;
    }
    const action = next.wish(actions.view!);
    // made on what the last answer left, which the page may not have been told yet
    const got = action ? await doing.ask(action, true, next.ask) : "done";
    actions.unask(next.ask);
    if (got !== "done") {
      if (got?.why === "busy" && busy) line.waiting.unshift({ ...next, wish: busy, busy: undefined, ask: actions.ask(busy, true) });
      else {
        const dropped = line.waiting.filter((w) => w.doing === doing);
        line.waiting = line.waiting.filter((w) => w.doing !== doing);
        for (const w of dropped) actions.unask(w.ask);
      }
    }
  }
  line.sending = false;
}
