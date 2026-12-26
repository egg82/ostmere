// The new game's served page (ashfall_app/static/new.html, at /new), beside today's (main.ts).
import { follow } from "./prefs/page";
import { start } from "./reset/index";
import { servedArt } from "./reset/shell/art";
import { enter } from "./reset/shell/enter";
import { Served } from "./reset/shell/served";

follow();
const by = (id: string): HTMLElement => {
  const node = document.getElementById(id);
  if (!node) throw new Error(`new.html has no #${id}`);
  return node;
};
const server = new Served();
await enter({ way: by("way-in"), begin: by("begin") as HTMLButtonElement, away: by("away"), limited: by("limited") }, server, () => start(by("page"), server, servedArt));
