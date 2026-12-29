// The fake DOM's selectors: tags, classes, [attr] and [attr="v"], :scope, :checked, :not([hidden]), descendant and child
// combinators, selector lists. A selector is read once and kept: a page is asked the same ones at every node, every press.
import type { FakeEl } from "./fake-dom";

interface Compound { tag: string; hidden: boolean; scope: boolean; checked: boolean; classes: string[]; attrs: [string, string | undefined][] }
type Chain = (Compound | ">")[];

const read = new Map<string, Chain[]>();

export function compile(selector: string): Chain[] {
  let got = read.get(selector);
  if (!got) {
    got = selector.split(",").map((s) => (s.trim().match(/>|(?:[^\s>[\]]+|\[[^\]]*\])+/g) ?? [])   // whitespace inside [attr="a b"] stays
      .map((part) => (part === ">" ? part : compound(part))));
    read.set(selector, got);
  }
  return got;
}

function compound(sel: string): Compound {
  const out: Compound = { tag: "", hidden: false, scope: false, checked: false, classes: [], attrs: [] };
  if (sel === "*") return out;
  if (sel.endsWith(":not([hidden])")) return { ...compound(sel.slice(0, -":not([hidden])".length)), hidden: true };
  const m = /^([a-z][\w-]*)?((?:\.[\w-]+|\[[^\]]+\]|:scope|:checked)*)$/i.exec(sel);
  if (!m) throw new Error(`fake-dom: selector not understood: ${sel}`);
  out.tag = m[1] ?? "";
  for (const part of m[2]!.match(/\.[\w-]+|\[[^\]]+\]|:scope|:checked/g) ?? []) {
    if (part === ":scope") out.scope = true;
    else if (part === ":checked") out.checked = true;
    else if (part.startsWith(".")) out.classes.push(part.slice(1));
    else {
      const a = /^\[([\w-]+)(?:="?([^"\]]*)"?)?\]$/.exec(part);
      if (!a) throw new Error(`fake-dom: attribute selector not understood: ${part}`);
      out.attrs.push([a[1]!, a[2]]);
    }
  }
  return out;
}

export const hasClass = (names: string, name: string): boolean => names.includes(name) && names.split(" ").includes(name);

function fits(n: FakeEl, c: Compound, scope?: FakeEl): boolean {
  if ((c.tag && n.tagName !== c.tag) || (c.hidden && n.hidden) || (c.scope && n !== scope) || (c.checked && !n.checked)) return false;
  for (const name of c.classes) if (!hasClass(n.className, name)) return false;
  for (const [name, value] of c.attrs) {
    const v = n.attr(name);
    if (v === undefined || (value !== undefined && v !== value)) return false;
  }
  return true;
}

function along(n: FakeEl | null, chain: Chain, i: number, scope?: FakeEl): boolean {
  if (!n || !fits(n, chain[i] as Compound, scope)) return false;
  if (i === 0) return true;
  if (chain[i - 1] === ">") return along(n.parent, chain, i - 2, scope);
  for (let a = n.parent; a; a = a.parent) if (along(a, chain, i - 1, scope)) return true;
  return false;
}

export function matches(n: FakeEl, chains: Chain[], scope?: FakeEl): boolean {
  for (const chain of chains) if (along(n, chain, chain.length - 1, scope)) return true;
  return false;
}

/** A tree walker of the text nodes, in the page's order, which is all a part asks one for: each with its words and its element. */
export function textWalk(root: FakeEl): { nextNode(): { data: string; parentElement: FakeEl } | null } {
  const under = (n: FakeEl): { data: string; parentElement: FakeEl }[] =>
    n.childNodes.flatMap((k) => (typeof k === "string" ? [{ data: k, parentElement: n }] : under(k)));
  const all = under(root);
  let at = 0;
  return { nextNode: () => all[at++] ?? null };
}
