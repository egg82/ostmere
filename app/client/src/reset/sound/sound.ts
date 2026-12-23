// The page's sound: the mute button, the captions, and what the view lists, played.
import { browserSoundSwitch } from "../../audio/mute";
import type { Held } from "../shell/held";
import { placeOnScreen } from "../shell/place";
import { muteButton } from "./button";
import { captions } from "./caption";
import { Playing } from "./playing";
import { webSpeaker, type SpeakerContext } from "./speaker";

async function fetchRecording(recording: string): Promise<ArrayBuffer> {
  const got = await fetch(`/assets/audio/${recording}.ogg`);
  if (!got.ok) throw new Error(`no recording ${recording}`);
  return got.arrayBuffer();
}

export function pageSound(held: Held): void {
  const mute = browserSoundSwitch();
  const speaker = webSpeaker({ makeContext: () => new AudioContext({ latencyHint: "interactive" }) as unknown as SpeakerContext, fetchBytes: fetchRecording, page: document, mute });
  const said = captions();
  const playing = new Playing({ speaker, mute, page: document, place: placeOnScreen, storage: () => localStorage, caption: (words) => said.show(words) });
  const button = muteButton(mute, () => playing.changed());
  document.body.append(button.node, said.node);
  // any tap may be the first, or may have changed the place on screen, which it has once its own work is done
  const tapped = () => { speaker.unlock(); setTimeout(() => playing.changed()); };
  for (const event of ["click", "keydown"]) document.addEventListener(event, tapped, true);
  addEventListener("popstate", () => setTimeout(() => playing.changed()));
  held.onChange((sent) => {
    if (sent.kind !== "view") return;
    button.draw(sent.view);
    playing.draw(sent.view.sounds);
  });
}
