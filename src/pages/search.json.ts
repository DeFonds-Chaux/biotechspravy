import { getCollection } from 'astro:content';
import { TEMY } from '../lib/temy';

const clean = (md: string) =>
  md
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/[*_#>`|]/g, ' ')
    .replace(/^-{3,}$/gm, ' ')
    .replace(/\s+/g, ' ')
    .trim();

export async function GET() {
  const posts = (await getCollection('articles', (p) => !p.data.draft))
    .sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
  const items = posts.map((p) => ({
    id: p.id,
    title: p.data.title,
    description: p.data.description,
    category: p.data.category,
    kw: TEMY.find((t) => t.name === p.data.category)?.keywords ?? '',
    date: p.data.date.toISOString(),
    text: clean([...p.data.skratka, p.body ?? ''].join(' ')),
  }));
  return new Response(JSON.stringify(items), { headers: { 'Content-Type': 'application/json' } });
}
