// The keys of a share (SC38): in the mix editor's open row, and on a card that asks for one (765).
import { setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";

/** The shares in a hundred. */
export const SHARES = [10, 25, 33, 50, 75] as const;
/** The key that takes the job out of the mix (773). */
export const OUT = 0;
/** All the keys, in their order: that one stands after the shares, and apart from them. */
export const KEYS = [...SHARES, OUT] as const;
export const THIRD = 3333;

/** What a key says and how it stands. `says` is the part of the key that holds its word. */
export function keyFace(ctx: ScreenContext, key: number, button: HTMLElement, says: HTMLElement = button): void {
  button.classList.toggle("key-out", key === OUT);
  setText(says, key === OUT ? ctx.word("share_out") : String(key));
}
