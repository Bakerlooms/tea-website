import { flatJson, flatForm, formMediaType, enquiryEnvelope } from '../../lib/server/enquiry-input.mjs';
import type { APIContext } from 'astro';
import { resolveEnv } from '../../lib/server/env';
import { handleContact } from '../../lib/server/contact';
export const prerender = false;
const reply=(status:number,message:string,ok=false)=>new Response(JSON.stringify({ok,message}),{status,headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
export async function POST(context: APIContext){
 const r=context.request;
 const envelope=enquiryEnvelope(r);if(envelope)return reply(envelope,'Request blocked.');
 const origin=r.headers.get('origin');
 if(origin && origin!==context.url.origin)return reply(403,'Request blocked.');
 if(!r.body)return reply(400,'No form data.');
 const stream=r.body.getReader();let size=0;const chunks:Uint8Array[]=[];
 try{while(true){const {done,value}=await stream.read();if(done)break;size+=value.byteLength;if(size>20480){await stream.cancel();return reply(413,'Enquiry too long.');}chunks.push(value);}}catch{return reply(400,'Could not read enquiry.');}
 const bytes=new Uint8Array(size);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}
 let raw:any;
 try{const type=r.headers.get('content-type')||'';const text=new TextDecoder('utf-8',{fatal:true}).decode(bytes);if(formMediaType(type)==='application/json')raw=flatJson(text,'bulk');else if(formMediaType(type)==='application/x-www-form-urlencoded')raw=flatForm(new URLSearchParams(text),'bulk');else return reply(415,'Unsupported form format.');}catch{return reply(400,'Invalid enquiry.');}
 if(!raw||typeof raw!=='object'||Array.isArray(raw))return reply(400,'Invalid enquiry.');
 const field=(n:string,max:number)=>typeof raw[n]==='string'&&raw[n].length<=max?raw[n].trim():'';
 const name=field('name',80),company=field('company',120),email=field('email',120),phone=field('phone',30),whatsapp=raw.samePhone==='yes'?phone:field('whatsapp',30),qty=field('quantity',20),message=field('message',2000);
 const validPhone=(s:string)=>/^\+?[\d ()-]+$/.test(s)&&s.replace(/\D/g,'').length>=7&&s.replace(/\D/g,'').length<=15;
 if(name.length<2||company.length<2||!validPhone(phone)||!/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(email)|| (whatsapp&&!validPhone(whatsapp)) || (raw.whatsapp && raw.samePhone!=='yes' && !whatsapp)|| (raw.message&&!message)||!/^\d+(\.\d{1,3})?$/.test(qty)||Number(qty)<=0||Number(qty)>100000)return reply(422,'Please check your name, company, telephone, email and required quantity.');

 const oneLine=(s:string)=>s.replace(/[\r\n\x00-\x1f\x7f]/g,' ');
 const details=`Company/shop: ${oneLine(company)}\nWhatsApp: ${oneLine(whatsapp)||'Not provided'}\nQuantity required (kg): ${Number(qty)}\n\nMessage:\n${message||'Not provided'}`;
 try{const result=await handleContact(r,resolveEnv(context),{name,email,phone,subject:'Bulk Order Enquiry',message:details,website:field('website',200),ts:field('ts',30),turnstileToken:field('cf-turnstile-response',4096)},'bulk-order');
 if(result.ok && !result.stored)return reply(200,'Thank you for your enquiry.',true);
 return reply(result.status,result.ok?'Thank you. Your bulk enquiry has been received.':result.message,result.ok);
 }catch{return reply(500,'Could not confirm submission. Please contact us directly.');}
}
export function GET(){return reply(405,'Use the bulk enquiry form.');}
