// The mix editor's Remove, its kept drafts and a new mix's name (ui/mixes/editor.ts): a row's control says Remove while ✕ stays the
// close; closing with unsaved edits keeps them for the next Edit; a new mix is named from its tasks until the player names it.
import { fakeDocument, FakeEl, FakeEvent, install } from "../../fake-dom";
import { testContext } from "../../context";
import { fixtureStep } from "../../../fixtures/steps";
import type { Decision, View } from "../../../src/api/types";
import { NewMarks } from "../../../src/game/lessons/marks";
import { MixEditor } from "../../../src/ui/mixes/editor";
import type { PartContext } from "../../../src/ui/part";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}
const q = (root: FakeEl, sel: string): FakeEl[] => root.querySelectorAll(sel);
const one = (root: FakeEl, sel: string): FakeEl => {
  const found = q(root, sel)[0];
  if (!found) throw new Error(`no ${sel}`);
  return found;
};

const base = fixtureStep("rulestab", 100, { orders: [], extra: [] }).view;
const MIX = "Morning <b>fire</b> & wood";

function open(view: View, mixId: string | null): { editor: MixEditor; root: FakeEl; decided: Decision[]; text: (k: string) => string } {
  const { ctx } = testContext();
  const decided: Decision[] = [];
  ctx.actions.decide = (d: Decision) => { decided.push(d); };
  ctx.actions.dryRun = () => Promise.resolve(view);
  const editor = new MixEditor(ctx as PartContext, () => undefined, new NewMarks());
  document.body.replaceChildren(editor.root);
  const root = fakeDocument.body.firstElementChild;
  if (!root) throw new Error("nothing mounted");
  editor.update(view);
  if (mixId === null) editor.showNew(view); else editor.show(view, mixId);
  return { editor, root, decided, text: (k) => ctx.catalog.text.get(k) };
}
const name = (root: FakeEl): string => one(root, ".editor-name").value;
const typeName = (root: FakeEl, v: string): void => {
  one(root, ".editor-name").value = v;
  one(root, ".editor-name").dispatchEvent(new FakeEvent("input"));
};
const names = (root: FakeEl): string[] => q(root, ".entry-name").map((n) => n.textContent);

{  // a row's control is a labelled Remove; the close is the one ✕
  const { root, text } = open(base, MIX);
  expect("every row says Remove", q(root, ".entry-remove").map((b) => b.textContent), [text("ui.order.remove"), text("ui.order.remove")]);
  expect("and only the close is a ✕", q(root, "button").filter((b) => b.textContent === "✕").map((b) => b.className), ["editor-close"]);
}

{  // closing with unsaved edits keeps them; reopening the same mix restores them, with no question asked
  const first = open(base, MIX);
  const before = names(first.root);
  q(first.root, ".entry-remove")[1]!.click();
  typeName(first.root, "Kept name");
  first.editor.close();
  first.editor.show(base, MIX);
  expect("the removed row stays removed", names(first.root), [before[0]]);
  expect("and the typed name is back", name(first.root), "Kept name");
  expect("nothing was saved", first.decided.length, 0);
}
{  // a mix opened unchanged keeps no draft, and Save drops it
  const e = open(base, MIX);
  e.editor.close();
  e.editor.show(base, MIX);
  expect("untouched: as saved", [names(e.root).length, name(e.root)], [2, MIX]);
  q(e.root, ".entry-remove")[1]!.click();
  one(e.root, ".editor-head .primary").click();
  expect("Save sent the edit", e.decided.some((d) => d.kind === "save_mix"), true);
  e.editor.show(base, MIX);
  expect("a saved edit leaves no draft", names(e.root).length, 2);
}
{  // a draft of a mix that has since changed is not restored over it
  const e = open(base, MIX);
  q(e.root, ".entry-remove")[1]!.click();
  e.editor.close();
  const changed: View = { ...base, mixes: base.mixes.map((m) => (m.id === MIX ? { ...m, components: m.components.slice(0, 1).map((c) => ({ ...c, share_bp: 10000 })) } : m)) };
  e.editor.update(changed);
  e.editor.show(changed, MIX);
  expect("the saved mix wins", names(e.root).length, 1);
}

{  // a new mix is named from its tasks until the player names it
  const e = open(base, null);
  expect("no name yet: the field shows its placeholder", [name(e.root), Reflect.get(one(e.root, ".editor-name"), "placeholder")], ["", e.text("ui.mix.new")]);
  expect("and a pencil beside it", q(e.root, ".editor-name-mark").length, 1);
  one(e.root, ".add-fold").click();
  q(e.root, ".add-card")[0]!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
  const one1 = name(e.root);
  expect("one task: its name", one1.length > 0 && !one1.includes(" + ") ? true : one1, true);
  q(e.root, ".add-card")[0]!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
  expect("two tasks: both, in order", name(e.root).split(" + ").length, 2);
  typeName(e.root, "Mine");
  q(e.root, ".add-card")[0]!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
  expect("a name the player typed is left alone", name(e.root), "Mine");
}
