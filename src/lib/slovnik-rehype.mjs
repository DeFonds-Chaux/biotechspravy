// V texte článku podčiarkne prvý výskyt každého pojmu zo slovníka (nie v nadpisoch, odkazoch a grafoch).
import { readFileSync } from 'node:fs';
const data = JSON.parse(readFileSync(new URL('../data/slovnik.json', import.meta.url), 'utf8'));
const pojmy = data.flatMap((g) => g.pojmy).map((p) => ({ ...p, re: new RegExp(`(?<![\\p{L}\\p{N}-])(?:${p.vzor})(?![\\p{L}\\p{N}-])`, 'iu') }));
const SKIP = new Set(['a', 'h1', 'h2', 'h3', 'h4', 'code', 'pre', 'svg', 'figure', 'th', 'script', 'style']);
export default function slovnik({ base = '' } = {}) {
  return (tree) => {
    const left = new Set(pojmy);
    let stop = false;
    const split = (text) => {
      let best = null;
      for (const p of left) {
        const m = p.re.exec(text);
        if (m && (!best || m.index < best.m.index || (m.index === best.m.index && m[0].length > best.m[0].length))) best = { p, m };
      }
      if (!best) return [{ type: 'text', value: text }];
      left.delete(best.p);
      const { p, m } = best, end = m.index + m[0].length;
      return [
        ...(m.index ? [{ type: 'text', value: text.slice(0, m.index) }] : []),
        { type: 'element', tagName: 'a', properties: { className: ['pojem'], href: `${base}/slovnik/#${p.id}`, dataNazov: p.nazov + (p.skratka ? ` (${p.skratka})` : ''), dataKratko: p.kratko }, children: [{ type: 'text', value: m[0] }] },
        ...split(text.slice(end)),
      ];
    };
    const walk = (n) => {
      if (!n.children) return;
      const out = [];
      for (const c of n.children) {
        if (c.type === 'element' && c.tagName === 'h2' && /^Zdroje/.test(c.children[0]?.value ?? '')) stop = true;
        if (!stop && c.type === 'text') { out.push(...split(c.value)); continue; }
        if (c.type === 'element' && !SKIP.has(c.tagName)) walk(c);
        out.push(c);
      }
      n.children = out;
    };
    walk(tree);
  };
}
