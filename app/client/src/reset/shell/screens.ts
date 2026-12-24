// Which screen is up: the first row whose `when` holds.
import { endScreen } from "../scene/end";
import { hasPlay, sceneScreen } from "../scene/scene";
import type { Asking } from "../questions/asking";
import { questionScreen } from "../questions/question";
import { waitingScreen } from "../questions/waiting";
import type { ScreenContext, ScreenRow } from "./screen";

/** Made once for each page: what the player has gone past is remembered for as long as the page is open. `pages`
 * are what the player goes to by themselves, and the town is under them all. */
export function screens(asking: Asking, strip: Pick<ScreenContext, "fits" | "stood">, past: Set<string>, pages: readonly ScreenRow[], home: ScreenRow["make"]): readonly ScreenRow[] {
  return [
    { id: "scene", goalOnly: true, when: (v) => hasPlay(v, past, strip), make: (ctx) => sceneScreen(ctx, past) },
    { id: "end", goalOnly: true, when: (v) => v.end !== null && !past.has(`end:${v.end.edge}`), make: (ctx) => endScreen(ctx, past) },
    { id: "question", when: (v) => asking.asked(v) !== null, make: questionScreen },
    { id: "waiting", when: () => asking.listed, make: waitingScreen, keepsPlace: true },
    ...pages,
    { id: "home", when: () => true, make: home, keepsPlace: true },
  ];
}
