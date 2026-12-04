export async function resolveEnv(context: any): Promise<any> {
  const fromLocals = context && context.locals && context.locals.runtime ? context.locals.runtime.env : null;
  if (fromLocals) return fromLocals;
  try {
    const mod: any = await import('cloudflare:workers');
    return mod && mod.env ? mod.env : {};
  } catch {
    return {};
  }
}