import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const articles = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/articles' }),
  schema: z.object({
    title: z.string(),
    description: z.string(),
    date: z.coerce.date(),
    updated: z.coerce.date().optional(),
    seoTitle: z.string().optional(),
    category: z.string().default('Onkológia'),
    draft: z.boolean().default(false),
  }),
});

export const collections = { articles };
