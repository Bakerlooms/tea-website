import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import markdoc from '@astrojs/markdoc';
import keystatic from '@keystatic/astro';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig(({ command }) => ({
  integrations: [
    react(),
    markdoc(),
    ...(command === 'dev' ? [keystatic()] : []),
  ],
  vite: {
    plugins: [tailwindcss()],
  },
}));