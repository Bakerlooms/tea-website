import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import markdoc from '@astrojs/markdoc';
import sitemap from '@astrojs/sitemap';
import keystatic from '@keystatic/astro';
import tailwindcss from '@tailwindcss/vite';

const localEditor = process.env.npm_lifecycle_event === 'dev';

export default defineConfig({
  site: 'https://tea-website.bakerlooms.workers.dev',
  integrations: [
    react(),
    markdoc(),
    sitemap(),
    ...(localEditor ? [keystatic()] : []),
  ],
  vite: {
    plugins: [tailwindcss()],
  },
});