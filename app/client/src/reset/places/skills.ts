// Each skill's row on the town's page, under the stores (SC3): its level, the bar to the next, what that brings and what raises it.
import { el, keyed, setText } from "../../ui/dom";
import { heldAt, listed } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";
import { putNotes } from "../talk/notes";

type Skill = View["skills"][number];

export class SkillList {
  readonly node = el("ul", "skill-list");
  private rows = new Map<string, SkillRow>();

  constructor(private readonly ctx: ScreenContext) {}

  draw(view: View): void {
    this.rows = keyed(this.node, view.skills, (s) => s.skill, this.rows, () => new SkillRow(this.ctx));
    for (const s of view.skills) this.rows.get(s.skill)!.draw(s, view);
    this.node.hidden = view.skills.length === 0;
  }

  /** Brings this one on screen, and the keyboard to it. */
  show(id: string): void {
    const row = this.rows.get(id);
    row?.node.scrollIntoView({ block: "center" });
    row?.node.focus({ preventScroll: true });
  }
}

class SkillRow {
  readonly node = el("li", "skill-row");
  private readonly name = el("span", "skill-name");
  private readonly level = el("span", "skill-level");
  private readonly track = el("span", "skill-track");
  private readonly fill = el("span", "skill-fill");
  private readonly brings = el("span", "skill-brings");
  private readonly cards = el("span", "skill-cards");
  private readonly notes = el("div", "skill-notes");

  constructor(private readonly ctx: ScreenContext) {
    this.node.tabIndex = 0;
    this.track.setAttribute("role", "progressbar");
    this.track.append(this.fill);
    this.node.append(this.name, " ", this.level, this.track, this.brings, " ", this.cards, this.notes);
  }

  draw(skill: Skill, view: View): void {
    const { ctx } = this;
    this.node.dataset["skill"] = skill.skill;
    setText(this.name, skill.name);
    setText(this.level, ctx.word("level", { n: String(skill.level) }));
    this.track.hidden = skill.level_to === null;
    if (skill.level_to !== null) {
      const done = Math.min(1, Math.max(0, (heldAt(skill.now, ctx.now()) - skill.level_from) / (skill.level_to - skill.level_from)));
      this.fill.style.transform = `scaleX(${done})`;
      this.track.setAttribute("aria-label", skill.name);
      this.track.setAttribute("aria-valuemin", "0");
      this.track.setAttribute("aria-valuemax", "100");
      this.track.setAttribute("aria-valuenow", String(Math.floor(done * 100)));
    }
    this.brings.hidden = skill.brings === null;
    setText(this.brings, skill.brings ?? "");
    const names = skill.raised_by.map((id) => view.cards.find((c) => c.card === id)!.name);
    this.cards.hidden = names.length === 0;
    setText(this.cards, names.length === 0 ? "" : ctx.word("skill_cards", { cards: listed(names) }));
    putNotes(this.notes, ctx.notes.beside(ctx, view, "skill", skill.skill));
  }
}
