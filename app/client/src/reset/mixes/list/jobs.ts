// What a mix does, as every row of the list says it: its first jobs with their shares, and its split under them.
import { el } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { hueOf } from "../bar";
import { nameOf, stalled } from "../facts";
import { refOf, wholes, WHOLE } from "../shares";

type Mix = View["mixes"][number];
const JOBS = 3;

export interface JobsSaid { jobs: HTMLElement; bar: HTMLElement; draw(view: View, day: View["days"][number] | undefined, mix: Mix): void }

export function jobsSaid(ctx: ScreenContext): JobsSaid {
  const jobs = el("small", "tq-jobs"), bar = el("span", "tq-bar");
  let drawn = "";
  bar.setAttribute("aria-hidden", "true");
  return {
    jobs,
    bar,
    draw: (view, day, mix) => {
      const said = mix.parts.map((p) => ({ name: nameOf(view, mix, refOf(p)), share: p.share }));
      const still = stalled(ctx, view, day, mix.parts);
      const what = JSON.stringify([said, still]);
      if (what === drawn) return;
      drawn = what;
      const more = said.length - JOBS, percent = wholes(said).parts;
      jobs.replaceChildren(...[...said.slice(0, JOBS).map((p, i) => `${p.name} ${percent[i]}%`), ...(more > 0 ? [`+${more}`] : [])].flatMap((text) => [el("span", "", text), " "]));
      bar.replaceChildren(...said.map((p, i) => {
        const seg = el("i", `${hueOf(i)}${still[i] ? " faded" : ""}`);
        seg.style.width = `${(p.share / WHOLE) * 100}%`;
        return seg;
      }));
    },
  };
}
