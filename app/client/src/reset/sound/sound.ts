// The page's sound: the captions, and what the view lists, played.
import { browserSoundSwitch } from "../../audio/mute";
import { chosen } from "../../prefs/choices";
import type { Held } from "../shell/held";
import { placeOnScreen } from "../shell/place";
import { captions } from "./caption";
import { hearCues } from "./cues";
import type { LevelKind } from "./levels";
import { jobEnds } from "./done";
import { Playing } from "./playing";
import { presses } from "./press";
import { webSpeaker, type SpeakerContext } from "./speaker";

async function fetchRecording(recording: string): Promise<ArrayBuffer> {
  const got = await fetch(`/assets/audio/${recording}.ogg`);
  if (!got.ok) throw new Error(`no recording ${recording}`);
  return got.arrayBuffer();
}

/** A scene, or the end: no piece of music starts over one. */
const SCENES = ".scene-screen, .end-screen";
const TICK_MS = 1000;

export function pageSound(held: Held): void {
  const mute = browserSoundSwitch();
  const speaker = webSpeaker({ makeContext: () => new AudioContext({ latencyHint: "interactive" }) as SpeakerContext, fetchBytes: fetchRecording, page: document, mute });
  const said = captions();
  const playing = new Playing({
    speaker, mute, choices: () => chosen(), page: document, place: placeOnScreen, storage: () => localStorage, caption: said.show, captionsInTurn: said.inTurn,
    now: Date.now, after: (fn, ms) => { setTimeout(fn, ms); }, draw: Math.random, log: (line) => console.info(line), scene: () => document.querySelector(SCENES) !== null,
  });
  hearCues(playing);
  const pressed = presses(speaker, Math.random), jobs = jobEnds();
  pressed.hear(document);
  document.addEventListener("visibilitychange", () => { if (document.hidden) jobs.away(); });
  const tick = () => { playing.tick(); setTimeout(tick, TICK_MS); };
  setTimeout(tick, TICK_MS);
  document.body.append(said.node);
  // any tap may be the first, or may have changed the place on screen, which it has once its own work is done
  const moved = (tap = false) => { playing.changed(tap); said.place(); };
  const tapped = () => { speaker.unlock(); setTimeout(() => moved(true)); };
  for (const event of ["click", "keydown"]) document.addEventListener(event, tapped, true);
  // a level of the settings (foot/more/sound.ts): what sounds moves with it, and once let go it is heard
  const level = (event: Event) => (event.target as HTMLElement).dataset?.["level"] as LevelKind | undefined;
  document.addEventListener("input", (event) => { if (level(event)) speaker.levels(); });
  document.addEventListener("change", (event) => { const kind = level(event); if (kind) playing.sample(kind); });
  addEventListener("popstate", () => setTimeout(() => moved()));
  held.onChange((sent) => {
    if (sent.kind !== "view") return;
    playing.draw(sent.view.sounds);
    pressed.list(sent.view.presses);
    if (!document.hidden && jobs.seen(sent.view)) pressed.play("done");
    said.place();
    // a scene the view brings is on the page once the view's own work is done: the beds ease as it opens
    setTimeout(() => moved());
  });
}
