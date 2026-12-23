// Which screen is up: the first row whose `when` holds.
import { endScreen } from "../scene/end";
import { hasPlay, sceneScreen } from "../scene/scene";
import { homeScreen } from "./home";
import type { ScreenRow } from "./screen";

/** Made once for each page: what the player has gone past is remembered for as long as the page is open. */
export function screens(): readonly ScreenRow[] {
  const past = new Set<string>();
  return [
    { id: "scene", when: (v) => hasPlay(v, past), make: (ctx) => sceneScreen(ctx, past) },
    { id: "end", when: (v) => v.end !== null && !past.has("end"), make: (ctx) => endScreen(ctx, past) },
    { id: "home", when: () => true, make: homeScreen },
  ];
}
