import { env as workerEnv } from 'cloudflare:workers';

// Astro 6+ uses the Cloudflare Workers environment directly.
// Never access the removed Astro.locals.runtime interface.
export function resolveEnv(_context: unknown): any {
  return workerEnv;
}
