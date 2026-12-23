// The new game's page on payloads of fixtures/reset, against the fake DOM.
import { readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import { Actions } from "../../src/reset/shell/actions";
import { Held } from "../../src/reset/shell/held";
import { Shell } from "../../src/reset/shell/shell";
import { fixtureArt } from "../../fixtures/reset-art";
import { fixtureServer, type FixtureServer, type Payload } from "../../fixtures/reset-server";
import { fakeDocument, install, type FakeEl } from "../fake-dom";

export const payload = <T extends Payload>(name: string): T => JSON.parse(readFileSync(`fixtures/reset/${name}.json`, "utf8")) as T;
export const wait = (ms = 0): Promise<void> => new Promise((done) => { setTimeout(done, ms); });

export interface Page {
  root: FakeEl;
  server: FixtureServer;
  main(): FakeEl;
  rest(): FakeEl;
  lines(): FakeEl[];
}

/** The page once its first line is up. `change` may break the server first. */
export async function page(names: string[], change: (server: FixtureServer) => void = () => undefined): Promise<Page> {
  install();
  fakeDocument.body.replaceChildren();
  const made = document.createElement("div");
  document.body.append(made);
  const root = fakeDocument.body.children[0]!;
  const server = fixtureServer(names.map((n) => payload(n)), payload<Wire["Shown"]>("quiet"));
  change(server);
  const held = new Held();
  const actions = new Actions(server, held);
  new Shell(made, held, actions, fixtureArt);
  await actions.open();
  await wait(80);
  const one = (selector: string): FakeEl => {
    const found = root.querySelector(selector);
    if (!found) throw new Error(`nothing on screen is ${selector}`);
    return found;
  };
  return { root, server, main: () => one(".main-button"), rest: () => one(".quiet-button"), lines: () => root.querySelectorAll(".said") };
}
