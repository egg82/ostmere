// Under the name on a person's day (SC84, SC72): their face, what they are doing now in the words that a tap on them in the picture
// gives, unless the card of it stands under "Now" (now.ts), where they are when away from town and the crew that has them; and, apart, any answer about them that can still be changed (SC20),
// which stands under their rules (page.ts).
import { el, only, setText } from "../../../ui/dom";
import { idleDay, idleSaid } from "../../places/idle";
import { TOWN } from "../../places/town";
import { hurtNow } from "../../party/hurt";
import { fill, shortJobs, type Day, type Person } from "../../places/townsrow";
import { changeableOn, decidedRows, type Decided } from "../../questions/changeable";
import { face } from "../../scene/face";
import type { ScreenContext, View } from "../../shell/screen";
import { Still } from "../../work/press";
import { opens } from "../../sound/press";

/** The line, the idle one having the dot on their face too, then the rest of what the town knows of them. */
function saidOf(ctx: ScreenContext, view: View, p: Person, doing: string): HTMLElement {
  const said = el("span", "person-said");
  const hurt = hurtNow(ctx, view, p.person);
  const idle = hurt !== null ? "" : p.stands_idle ? idleSaid(ctx, view, idleDay(view, p)) : p.day_off ? ctx.word("off_short") : "";
  const at = p.at_place?.id !== TOWN ? p.at_place?.name ?? null : null;
  if (hurt !== null) said.append(el("span", "hurt-until", hurt));
  if (idle) said.append(el("span", "person-idle", idle));
  else if (doing && hurt === null) said.append(el("span", "person-doing", doing));
  if (at !== null) said.append(" ", el("span", "person-at", at));
  if (p.kept !== null) said.append(" ", el("span", "person-kept", p.kept));
  said.append(...shortJobs(ctx, view, p));
  return said;
}

export function dayWho(ctx: ScreenContext, redraw: () => void) {
  const node = el("section", "day-who");
  const head = el("div", "person-head"), answers = el("div", "person-answers");
  const crew = el("button", "quiet-button mt-crew");
  const still = new Still(ctx.press, redraw);
  let decided = new Map<string, Decided>(), has = "";
  crew.type = "button";
  opens(crew);
  crew.addEventListener("click", () => { ctx.goTo({ page: "rules", id: has }); });
  node.append(head, crew);
  return {
    node,
    answers,
    /** `day`: theirs, where the player can set it. */
    draw(view: View, p: Person | undefined, day: Day | undefined): void {
      node.hidden = !p;
      if (!p) { answers.hidden = true; return; }
      const carded = p.card !== null && view.cards.some((c) => c.card === p.card);
      const doing = carded ? "" : still.say(new Map([[p.person, p.job_name ?? ""]])).get(p.person)!;
      const said = saidOf(ctx, view, p, doing);
      const dot = p.stands_idle && hurtNow(ctx, view, p.person) === null;
      fill(head, [p.person, p.face, p.name, dot, said.innerHTML], () => [face(ctx.art, p.person, p.face, p.name, dot), said]);
      const by = view.days.find((d) => d.owner === day?.crew_has);
      has = by?.owner ?? "";
      crew.hidden = !by;
      setText(crew, by ? ctx.word("with_crew", { crew: by.name }) : "");
      decided = decidedRows(ctx, changeableOn(view, { person: p.person }), decided);
      only(answers, Array.from(decided.values(), (r) => r.node));
      answers.hidden = answers.childElementCount === 0;
    },
  };
}
