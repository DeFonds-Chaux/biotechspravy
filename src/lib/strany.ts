import { getCollection } from 'astro:content';
/** Počet článkov na jednej strane (úvod, Všetky články). */
export const NA_STRANU = 6;
export const clanky = async () => (await getCollection('articles', (p) => !p.data.draft))
  .sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf() || a.id.localeCompare(b.id)); // rovnaký deň: stále poradie
export const pocetStran = (n: number) => Math.max(1, Math.ceil(n / NA_STRANU));
