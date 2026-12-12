// The one-offs Hands lists first (docs/design/opening-screen/asks-and-cards.md, "Cards"): a card with a cap of 1 that can be
// started now (Ready iff blocker is null) and is not done, so two of them are never buried among the cards that repeat.
import type { Card } from "../../api/types";

/** `card` is a one-off the player can start and has not finished. */
export const openOneOff = (card: Card): boolean => card.cap === 1 && card.completions < card.cap && card.blocker === null;
