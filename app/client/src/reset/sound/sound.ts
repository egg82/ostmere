// The page's sound: the mute button, the captions, and what the view lists, played.
import { browserSoundSwitch } from "../../audio/mute";
import { phone } from "../frame/scroll";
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
  const speaker = webSpeaker({ makeContext: () => new AudioContext({ latencyHint: "interactive" }) as SpeakerContext, fetchBytes: fetchRecording, page: document, mute });
  const said = captions();
  const playing = new Playing({ speaker, mute, page: document, place: placeOnScreen, storage: () => localStorage, caption: said.show, captionsInTurn: said.inTurn });
  const button = muteButton(mute, () => playing.changed());
  /** In the head, and on a phone in the foot, once there is one. */
  const seat = () => {
    const at = document.querySelector(phone() ? ".foot" : ".game > .left") ?? (phone() ? null : document.body);
    if (!at || button.node.parentNode === at) return;
    if (phone()) at.prepend(button.node);
    else at.append(button.node);
  };
  seat();
  document.body.append(said.node);
  // any tap may be the first, or may have changed the place on screen, which it has once its own work is done
  const moved = () => { playing.changed(); said.place(); };
  const tapped = () => { speaker.unlock(); setTimeout(moved); };
  for (const event of ["click", "keydown"]) document.addEventListener(event, tapped, true);
  addEventListener("popstate", () => setTimeout(moved));
  held.onChange((sent) => {
    if (sent.kind !== "view") return;
    seat();
    button.draw(sent.view);
    playing.draw(sent.view.sounds);
    said.place();
  });
}
