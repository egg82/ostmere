// The way in: this browser's game is opened, or a button offers to begin one. No game is made but by that button. At /play, where
// the game's page is after the release, a browser with no game is sent to the front page instead, which has joining and the privacy link.
import { noteBegin } from "../../telemetry";
import type { Served } from "./served";

export interface WayIn {
  /** Holds the other two, and goes once the game is up. */
  way: HTMLElement;
  begin: HTMLButtonElement;
  /** Says that the server can't be reached. */
  away: HTMLElement;
}

export async function enter({ way, begin, away }: WayIn, server: Served, play: () => Promise<void>): Promise<void> {
  const attempt = async (pressed: boolean): Promise<void> => {
    begin.disabled = true;
    away.hidden = true;
    let there = false;
    try {
      there = await server.has();   // asked on each press too: after a lost answer there may be a game already
      if (!there && location.pathname === "/play") {
        location.replace("/");
        return;
      }
      if (!there && pressed) {
        noteBegin();
        await server.begin(new Date());
        there = true;
      }
    } catch {
      away.hidden = false;
    }
    begin.hidden = begin.disabled = there;
    if (!there) return;
    way.remove();
    await play();
  };
  begin.addEventListener("click", () => { void attempt(true); });
  await attempt(false);
}
