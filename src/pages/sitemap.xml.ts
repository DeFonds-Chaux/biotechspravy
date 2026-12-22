import { getCollection } from 'astro:content';
import { u } from '../lib/url';
import { TEMY } from '../lib/temy';
import { SHOW_PDUFA, SHOW_FDA_CALENDAR } from '../lib/features';

export async function GET({ site }: { site: URL }) {
  const posts = await getCollection('articles', (p) => !p.data.draft);
  const pages = ['/', '/clanky/', '/tyzdenny-vyhlad/', '/slovnik/', '/o-projekte/', '/ochrana-udajov/']
    .concat(SHOW_PDUFA ? ['/kalendar-pdufa/'] : [])
    .concat(SHOW_FDA_CALENDAR ? ['/fda-kalendar/'] : [])
    .concat(TEMY.filter((t) => posts.some((p) => p.data.category === t.name)).map((t) => `/temy/${t.slug}/`))
    .map((p) => ({ loc: new URL(u(p), site).href }));
  const articles = posts.map((p) => ({
    loc: new URL(u(`/clanky/${p.id}/`), site).href,
    lastmod: (p.data.updated ?? p.data.date).toISOString().slice(0, 10),
  }));
  const body =
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    [...pages, ...articles]
      .map((e: any) => `  <url><loc>${e.loc}</loc>${e.lastmod ? `<lastmod>${e.lastmod}</lastmod>` : ''}</url>`)
      .join('\n') +
    '\n</urlset>\n';
  return new Response(body, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
