// A scene, played: the picture above, then the lines, one at a press. A tap anywhere goes on, nothing goes by itself, and a line
// that waits goes on only by the thing it is about. The end of the last line is reported; a reload starts from the first again.
import { el, pulse, setText, tapFeedback } from "../../ui/dom";
import { itemsHeld, itemsNeeded, nameFor } from "../shell/amounts";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { lightWord, Pictured } from "./picture";
import { playOf, restOf, type Play } from "./play";
import { Saying } from "./saying";

/** The box for the lines is in the page this long before the first one, or a screen reader takes that one for old text. */
const FIRST_LINE_MS = 60;

export function hasPlay(view: View, past: ReadonlySet<string>, ctx: Pick<ScreenContext, "fits" | "stood">): boolean {
  return playOf(view, past, (ends) => ctx.fits(view, ends), ctx.stood) !== null;
}

export function sceneScreen(ctx: ScreenContext, past: Set<string>): Screen {
  return new SceneScreen(ctx, past);
}

class SceneScreen implements Screen {
  readonly node = el("main", "scene-screen");
  private readonly picture: Pictured;
  private readonly saying: Saying;
  private readonly rest = el("button", "quiet-button");
  /** Next, the thing to tap, or Go on: one button, so the keyboard never has to look for it. */
  private readonly main = el("button", "main-button");
  private play: Play | null = null;
  private shown = 0;
  /** The line last shown waits for its thing. */
  private waits = false;
  private reported: Promise<boolean> | null = null;
  private leaving = false;
  private view: View | null = null;

  constructor(private readonly ctx: ScreenContext, private readonly past: Set<string>) {
    this.picture = new Pictured(ctx.art);
    this.saying = new Saying(ctx);
    const bar = el("div", "scene-bar");
    this.main.type = this.rest.type = "button";
    bar.append(this.rest, this.main);
    this.node.append(this.picture.node, this.saying.node, bar);
    this.main.addEventListener("click", () => this.press());
    this.rest.addEventListener("click", () => this.showRest());
    this.node.addEventListener("click", (e) => this.tapped(e));
    this.node.addEventListener("keydown", (e) => { if (e.repeat && (e.key === "Enter" || e.key === " ")) e.preventDefault(); });   // a key held down is one press
  }

  holding(): boolean {
    return this.play !== null;
  }

  draw(view: View): void {
    const play = playOf(view, this.past, (ends) => this.ctx.fits(view, ends), this.ctx.stood);
    if (!play || play.key === this.play?.key) return;
    this.play = play;
    this.view = view;
    this.shown = 0;
    this.waits = this.leaving = false;
    this.reported = null;
    this.saying.clear();
    this.picture.point(null);
    this.picture.draw(play.picture, play.picture && this.ctx.word(lightWord(play.picture.light)));
    setText(this.rest, this.ctx.word("show_rest"));
    this.buttons();
    this.main.focus({ preventScroll: true });
    window.setTimeout(() => { if (this.play === play && this.shown === 0) this.begin(play); }, FIRST_LINE_MS);
  }

  private begin(play: Play): void {
    this.show(play.first);
    if (play.sceneId !== null && play.heard.length > 0) this.heard(play, play.ends);   // the jobs' words before it have come
  }

  private get finished(): boolean {
    return this.play !== null && this.shown === this.play.lines.length && !this.waits;
  }

  private tapped(e: Event): void {
    if ((e.target as Element).closest("button")) return;
    if (window.getSelection?.()?.type === "Range") return;   // words being picked out, not a tap
    if (this.saying.pageOn()) return;
    if (this.waits) for (const node of [this.picture.marked, this.main]) pulse(node, "here");
    else this.press();
  }

  private press(): void {
    if (!this.play || this.leaving) return;
    tapFeedback();
    if (this.waits) this.found();
    else if (this.finished) void this.leave(this.play);
    else this.show(this.play.whole ? this.play.lines.length : this.shown + 1);
  }

  /** Leaves the coming home for something it names. A scene that is still to play comes first. */
  private readonly follow = (go: () => void): void => {
    if (!this.play) return;
    this.gone(this.play);
    go();
  };

  /** The player has gone on from it. Of the coming home and a job's words the server is told here, and if it doesn't hear they are shown again. */
  private gone(play: Play): void {
    this.play = null;
    if (play.sceneId !== null) this.past.add(play.key);
    else this.heard(play, [play.key, ...play.ends]);
  }

  /** Its `keys` are gone past unless the server never hears of the words. */
  private heard(play: Play, keys: readonly string[]): void {
    for (const key of keys) this.past.add(key);
    this.ctx.actions.goingPast({ talk_ids: [...play.heard] }, () => { for (const key of keys) this.past.delete(key); });
  }

  private showRest(): void {
    if (!this.play || this.waits) return;
    tapFeedback();
    this.show(restOf(this.play.lines, this.shown));
  }

  /** The thing was tapped: on to the next line, or to the end if that was the last. */
  private found(): void {
    this.waits = false;
    this.picture.point(null);
    if (this.finished) this.close();
    else this.show(this.shown + 1);
  }

  /** Puts lines up until `count` are on screen. */
  private show(count: number): void {
    const { play } = this;
    if (!play) return;
    this.saying.add(play.lines.slice(this.shown, count), play.whole && this.view ? { view: this.view, went: this.follow } : null, play.heads);
    this.shown = count;
    const tap = play.lines[count - 1]?.tap ?? null;
    this.waits = tap !== null;
    if (tap) this.picture.point(tap, () => this.press());
    if (count === play.lines.length) this.reported = this.report(play);
    if (this.finished) this.close();
    else this.buttons();
  }

  private close(): void {
    this.saying.moved((this.play?.moved ?? []).flatMap((a) => {
      const n = (a.units < 0 ? itemsNeeded : itemsHeld)(a.units);
      return n === "0" ? [] : [{ out: a.units < 0, text: this.ctx.word(a.units < 0 ? "spent" : "gained", { n, item: nameFor(a, n) }) }];
    }));
    this.buttons();
  }

  private buttons(): void {
    const tap = this.waits ? this.play?.lines[this.shown - 1]?.tap : null;
    setText(this.main, tap ? tap.name : this.ctx.word(this.finished || this.play?.whole ? "go_on" : "next"));
    this.main.classList.toggle("thing", this.waits);
    const none = this.waits || this.finished || this.play?.whole === true;
    if (none && document.activeElement === this.rest) this.main.focus({ preventScroll: true });
    this.rest.disabled = none;
  }

  /** True once the server has the end of it. It is told once more after a refusal or no answer; false if that didn't do it either. */
  private async report(play: Play): Promise<boolean> {
    if (play.sceneId === null) return true;
    for (let asked = 0; asked < 2; asked++) {
      try {
        const refused = await this.ctx.actions.act({ kind: "scene_shown", scene_id: play.sceneId });
        if (!refused || refused.why === "gone") return true;   // gone: it isn't one of those still to be shown
      } catch { /* no answer */ }
    }
    return false;
  }

  private async leave(play: Play): Promise<void> {
    this.leaving = true;
    this.main.setAttribute("aria-busy", "true");
    let told = await this.reported;
    if (!told) told = await (this.reported = this.report(play));
    this.main.removeAttribute("aria-busy");
    this.leaving = false;
    if (!told) return setText(this.main, this.ctx.word("try_again"));   // still here: the next press asks again
    this.gone(play);
    this.ctx.done();
  }
}
