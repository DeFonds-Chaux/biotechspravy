import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';
import { KATEGORIE } from './lib/temy';

const articles = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/articles' }),
  schema: z.object({
    title: z.string(),
    description: z.string(),
    date: z.coerce.date(),
    updated: z.coerce.date().optional(),
    seoTitle: z.string().optional(),
    skratka: z.array(z.string()).max(4).default([]), // body „V skratke“ v tvare „Popis: text“
    category: z.enum(KATEGORIE),
    karta: z.object({ stitok: z.string(), titulok: z.string(), text: z.string() }).optional(), // texty hlavnej karty na titulke
    suvisiace: z.array(z.string()).default([]), // id článkov, ktoré majú ísť v „Ďalšie čítanie“ ako prvé
    draft: z.boolean().default(false),
  }),
});

export const collections = { articles };
