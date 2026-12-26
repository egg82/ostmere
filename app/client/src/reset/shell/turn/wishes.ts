// What is tapped while an earlier action of the page has no answer waits here, and is worked out from the view there is when its
// turn comes. A change that isn't taken drops what waits behind it.
import type { Doing } from "../../work/doing";
import type { Action, Actions } from "../actions";
import type { View } from "../screen";

/** What a tap asks for, or null when there is nothing left to ask. */
export type Wish = (view: View) => Action | null;

/** `rested` is told once nothing waits or is out. */
export function wishes(actions: Actions, doing: Doing, rested: () => void = () => undefined): (wish: Wish) => void {
  const waiting: Wish[] = [];
  let sending = false;
  async function send(): Promise<void> {
    sending = true;
    for (let wish = waiting.shift(); wish; wish = waiting.shift()) {
      await quiet(actions);
      const action = wish(actions.view!);
      // made on what the last answer left, which the page may not have been told yet
      if (action && await doing.ask(action, true) !== "done") waiting.length = 0;
    }
    sending = false;
    rested();
  }
  return (wish) => {
    waiting.push(wish);
    if (!sending) void send();
  };
}

/** Settles once nothing that was asked for is still out, whoever asked. */
async function quiet(actions: Actions): Promise<void> {
  for (let last: Promise<unknown> | null = null; last !== actions.answered();) {
    last = actions.answered();
    await last;
  }
}
