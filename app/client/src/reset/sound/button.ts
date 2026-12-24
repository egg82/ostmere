// One tap mutes everything (SC65): today's speaker, named by the state it is in, on the switch today's game keeps.
import type { SoundSwitch } from "../../audio/mute";
import { el } from "../../ui/dom";
import { wordIn } from "../shell/words";
import type { View } from "../shell/screen";

export function muteButton(mute: SoundSwitch, tapped: () => void): { node: HTMLButtonElement; draw(view: View): void } {
  const node = el("button", "sound-button sound-mute");
  node.type = "button";
  node.textContent = "\u266a";
  node.hidden = true;   // its name comes with the first view
  let view: View | null = null;
  const show = () => {
    if (!view) return;
    const on = mute.get();
    const name = wordIn(view, on ? "sound_on" : "sound_off");
    node.setAttribute("aria-label", name);
    node.title = name;
    node.classList.toggle("off", !on);
    node.hidden = false;
  };
  node.addEventListener("click", () => { mute.set(!mute.get()); show(); tapped(); });
  return { node, draw: (next) => { view = next; show(); } };
}
