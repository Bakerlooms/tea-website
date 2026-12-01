import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import markdoc from '@astrojs/markdoc';
import keystatic from '@keystatic/astro';
import tailwindcss from '@tailwindcss/vite';

const localEditor = process.env.npm_lifecycle_event === 'dev';

export default defineConfig({
  integrations: [
    react(),
    markdoc(),
    ...(localEditor ? [keystatic()] : []),
  ],
  vite: {
    plugins: [tailwindcss()],
  },
});