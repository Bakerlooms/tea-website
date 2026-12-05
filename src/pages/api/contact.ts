import { flatJson, flatForm, formMediaType, enquiryEnvelope } from '../../lib/server/enquiry-input.mjs';
import type { APIContext } from 'astro';
import { handleContact, MAX_BODY_BYTES } from '../../lib/server/contact';
import { resolveEnv } from '../../lib/server/env';
export const prerender = false;
function json(body: unknown, status: number): Response {
  return new Response(JSON.stringify(body), {status, headers:{'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'}});
}
const error = (status:number,code:string,message:string) => json({ok:false,code,message},status);
async function readBounded(request: Request): Promise<Uint8Array | null> {
  const reader = request.body?.getReader();
  if (!reader) return new Uint8Array();
  const bytes = new Uint8Array(MAX_BODY_BYTES);
  let size = 0;
  try {
    while (true) {
      const {done,value} = await reader.read();
      if (done) return bytes.slice(0,size);
      if (size + value.byteLength > MAX_BODY_BYTES) { await reader.cancel().catch(()=>{}); return null; }
      bytes.set(value,size); size += value.byteLength;
    }
  } finally { reader.releaseLock(); }
}
export async function POST(context: APIContext): Promise<Response> {
  const {request,url} = context;
  const envelope=enquiryEnvelope(request);
  if(envelope)return error(envelope,'invalid-envelope','Request blocked.');
  const origin = request.headers.get('origin');
  if (origin && origin !== url.origin) return error(403,'bad-origin','Request blocked.');
  if (Number(request.headers.get('content-length') || '0') > MAX_BODY_BYTES) return error(413,'too-large','Your message is too long.');
  const type = request.headers.get('content-type') || '';
  const media = formMediaType(type);
  const isJson = media === 'application/json';
  const wantsJson = isJson || (request.headers.get('accept') || '').includes('application/json') || request.headers.get('x-requested-with') === 'fetch';
  let raw: any;
  try {
    const bytes = await readBounded(request);
    if (bytes === null) return error(413,'too-large','Your message is too long.');
    if (isJson) {
      raw = flatJson(new TextDecoder('utf-8',{fatal:true}).decode(bytes) || '{}','contact');
      if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return error(400,'bad-request','We could not read that submission.');
    } else if (media === 'application/x-www-form-urlencoded' || media === 'multipart/form-data') {
      const form = await new Response(bytes as BodyInit,{headers:{'content-type':type}}).formData();
      flatForm(form.entries(),'contact');
      raw = {name:form.get('name'),email:form.get('email'),phone:form.get('phone'),subject:form.get('subject'),message:form.get('message'),website:form.get('website'),ts:form.get('ts'),turnstileToken:form.get('cf-turnstile-response')};
    } else return error(415,'unsupported-type','Unsupported form encoding.');
  } catch { return error(400,'bad-request','We could not read that submission.'); }
  try {
    const outcome = await handleContact(request,resolveEnv(context),raw);
    if (wantsJson) return json({ok:outcome.ok,code:outcome.code,message:outcome.message,errors:outcome.errors},outcome.status);
    return new Response(null,{status:303,headers:{location:outcome.ok?'/contact/sent':'/contact?error='+encodeURIComponent(outcome.code),'cache-control':'no-store'}});
  } catch {
    console.error('Bakerlooms contact: unexpected processing error');
    return error(500,'server-error','Something went wrong. Please email us at quality@bakerlooms.com.');
  }
}
export async function GET(): Promise<Response> { return error(405,'method-not-allowed','Use POST.'); }
