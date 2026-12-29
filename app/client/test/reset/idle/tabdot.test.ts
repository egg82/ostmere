// The idle dot of a phone's tab stands left of the icon and never past the tab's own edge (SC72): at 200% text a tab of 60 px
// put it half off the screen, and the Town tab's over the Tasks tab's count. Layout, which fake-dom cannot draw.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync("src/reset/css/scene/scene.css", "utf8");
const phone = /@media \(max-width: 1023px\) \{ \.tab\.idle-mark::after \{([^}]*)\}/.exec(css)?.[1] ?? "";
assert.ok(/right: auto;/.test(phone), phone);
assert.ok(/left: max\(\.25rem, calc\(50% - 1\.2rem\)\);/.test(phone), phone);
