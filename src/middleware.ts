import { defineMiddleware } from 'astro:middleware';
import security from './content/security/intelligence.json';
import {logRejectedRequest} from './lib/server/security-intelligence-runtime.mjs';
const securityHeaders: Record<string,string> = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
  "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'"
};
export const onRequest = defineMiddleware(async (context, next) => {
  const response = await next();
  if (!context.url.pathname.startsWith('/api/')) return response;
  if(security.enabled===true && !import.meta.env.DEV) { const {resolveEnv}=await import('./lib/server/env'); await logRejectedRequest(context,response,security,resolveEnv(context)); }
  const headers = new Headers(response.headers);
  for (const [key,value] of Object.entries(securityHeaders)) headers.set(key,value);
  headers.set('Cache-Control','no-store');
  headers.set('Cross-Origin-Resource-Policy','same-origin');
  headers.set('X-XSS-Protection','0');
  if (context.url.protocol==='https:' && context.url.hostname==='bakerlooms.com') headers.set('Strict-Transport-Security','max-age=86400');
  headers.set('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'");
  return new Response(response.body,{status:response.status,statusText:response.statusText,headers});
});
