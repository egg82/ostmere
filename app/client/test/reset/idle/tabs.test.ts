// The dot stands on the Town tab for anybody else and on Tasks for the player (SC72): heard in words, and not cleared by looking.
import assert from "node:assert/strict";
import { town, word } from "./view";

for (const idle of [{ them: true, me: false }, { them: false, me: true }, { them: false, me: false }]) {
  const p = await town(idle);
  const tab = (id: string) => p.root.querySelector(`.tab[data-tab="${id}"]`)!;
  assert.equal(tab("town").classList.contains("idle-mark"), idle.them);
  assert.equal(tab("town").textContent.includes(word("somebody_idle")), idle.them);
  assert.equal(tab("work").classList.contains("idle-mark"), idle.me);
  assert.equal(tab("work").textContent.includes(word("hands_idle")), idle.me);
}
