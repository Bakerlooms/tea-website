import { env as workerEnv } from 'cloudflare:workers';

// Cloudflare bindings and secrets. locals.runtime.env is used when the adapter
// provides it; the static cloudflare:workers import is the documented fallback.
// It must be a top-level import: a dynamic import() of this module specifier
// fails silently and leaves every binding undefined.
export function resolveEnv(context: any): any {
  const fromLocals =
    context && context.locals && context.locals.runtime ? context.locals.runtime.env : null;
  if (fromLocals) return fromLocals;
  try {
    return (workerEnv as any) || {};
  } catch {
    return {};
  }
}