// The page renews itself after a release by today's self-update (app/selfupdate.ts). This is what it must not cut: whatever is
// asked of the server and unanswered, and what the shell says is busy. The tab and the place are carried over the reload.
import { SelfUpdate } from "../app/selfupdate";
import type { AccountServer } from "./foot/device/account";
import type { Server } from "./shell/server";
import type { ScreenContext } from "./shell/screen";
import type { Shell } from "./shell/shell";

const WHERE = "ostmere.visited";
type Visited = ScreenContext["visited"];

/** Where the player was when the page reloaded itself, once; otherwise nowhere yet. */
export function cameBack(): Visited {
  const none: Visited = { place: null, tab: null, day: null };
  try {
    const kept = sessionStorage.getItem(WHERE);
    sessionStorage.removeItem(WHERE);
    return kept === null ? none : { ...none, ...(JSON.parse(kept) as Partial<Visited>) };
  } catch {
    return none;
  }
}

function keep({ place, tab }: Visited): void {
  try { sessionStorage.setItem(WHERE, JSON.stringify({ place, tab })); } catch { /* no storage: the reload starts at the first tab */ }
}

/** `server` and `account` are to be asked through; `watch` begins looking for a release. */
export function renewing(server: Server, account: AccountServer): { server: Server; account: AccountServer; watch(shell: Shell): void } {
  let waiting = 0;
  const counted = <A extends unknown[], R>(ask: (...args: A) => Promise<R>) => async (...args: A): Promise<R> => {
    waiting += 1;
    try { return await ask(...args); } finally { waiting -= 1; }
  };
  return {
    server: {
      open: counted(() => server.open()), act: counted((r) => server.act(r)), party: counted((r) => server.party(r)),
      preview: counted((r) => server.preview(r)), times: counted((r) => server.times(r)), book: counted(() => server.book()), day: counted((r) => server.day(r)),
      look: counted((r) => server.look(r)), feedback: counted((t) => server.feedback(t)), credits: counted(() => server.credits()),
    },
    account: {
      me: counted(() => account.me()), makeCode: counted(() => account.makeCode()), makeWords: counted(() => account.makeWords()),
      devices: counted(() => account.devices()), removeDevice: counted((id) => account.removeDevice(id)),
    },
    watch: (shell) => { new SelfUpdate(() => waiting > 0 || shell.busy, () => { keep(shell.visited); }); },
  };
}
