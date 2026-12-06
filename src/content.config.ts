import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
const articles = defineCollection({
  loader: glob({ pattern: '**/*.mdoc', base: './src/content/articles' }),
  schema: z.object({ title: z.string(), subtitle: z.string().nullable().optional(), summary: z.string().nullable().optional(), author: z.string().nullable().optional(), date: z.coerce.date().nullable().optional(), published: z.boolean().default(false), seoTitle: z.string().nullable().optional(), seoDescription: z.string().nullable().optional(), category: z.string().nullable().optional(), tags: z.string().nullable().optional(), coverImage: z.string().nullable().optional(), coverAlt: z.string().nullable().optional(), sources: z.array(z.object({ label: z.string(), url: z.string() })).default([]) }),
});
export const collections = { articles };
