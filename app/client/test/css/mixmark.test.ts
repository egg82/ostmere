// A closed row's mark starts its own line under the name, so it has no room before it (src/reset/css/mixes.css): the room is
// for a mark that follows other words. Layout, which fake-dom cannot draw.
import { readFileSync } from "node:fs";

const css = readFileSync("src/reset/css/mixes.css", "utf8");
const first = [...css.matchAll(/^\.mt \.tile-mark:first-child \{([^}]*)\}/gm)].map((m) => m[1] ?? "");
if (first.length !== 1 || !/margin-left: 0;/.test(first[0] ?? "")) throw new Error(`a mark that starts a line is set in from the name: ${JSON.stringify(first)}`);
