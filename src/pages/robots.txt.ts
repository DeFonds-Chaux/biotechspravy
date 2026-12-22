import { launched } from '../lib/url';

export const GET = () =>
  new Response(
    launched
      ? 'User-agent: *\nAllow: /\n\nUser-agent: Google-Extended\nAllow: /\n\nSitemap: https://biotechspravy.sk/sitemap.xml\n'
      : 'User-agent: *\nDisallow: /\n',
    { headers: { 'Content-Type': 'text/plain; charset=utf-8' } }
  );
