// Bounded, flat form parsing. Treat text as data; output encoding and prepared SQL remain mandatory.
const contact = new Set(['name','email','phone','subject','message','website','ts','turnstileToken','cf-turnstile-response']);
const bulk = new Set(['name','company','email','phone','whatsapp','samePhone','quantity','message','website','ts','cf-turnstile-response','turnstileToken']);
const control = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/u;
const unpaired = /[\uD800-\uDFFF]/u;
function accept(out,key,value,kind){
  const permitted = kind==='contact'?contact:kind==='bulk'?bulk:null;
  if(!permitted?.has(key)||Object.hasOwn(out,key))throw new Error('invalid-field');
  if(key==='ts'&&typeof value==='number'&&Number.isSafeInteger(value)&&value>=0)value=String(value);
  if(typeof value!=='string'||value.length>4096||control.test(value)||unpaired.test(value))throw new Error('invalid-value');
  if(key!=='message'&&/[\r\n\t]/u.test(value))throw new Error('invalid-line');
  out[key]=value;
}
export function flatJson(text,kind){
  if(typeof text!=='string'||text.length>20480)throw new Error('invalid-size');
  // JSON grammar limited to a flat object of scalars. A sticky token parser detects duplicate decoded keys.
  let i=0;const out=Object.create(null);
  const space=()=>{while(i<text.length&&/[ \t\r\n]/.test(text[i]))i++;};
  const ch=(c)=>{space();if(text[i++]!==c)throw new Error('invalid-json');};
  const token=/"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null/y;
  function read(){space();token.lastIndex=i;const m=token.exec(text);if(!m)throw new Error('invalid-json');i=token.lastIndex;return JSON.parse(m[0]);}
  ch('{');space();if(text[i]==='}'){i++;space();if(i!==text.length)throw new Error('invalid-json');return out;}
  for(let n=0;n<16;n++){
    const key=read();if(typeof key!=='string')throw new Error('invalid-key');ch(':');accept(out,key,read(),kind);space();
    if(text[i]==='}'){i++;space();if(i!==text.length)throw new Error('invalid-json');return out;}
    ch(',');
  }
  throw new Error('too-many-fields');
}
export function flatForm(entries,kind){
  const out=Object.create(null);let n=0;
  for(const [key,value] of entries){if(++n>16)throw new Error('too-many-fields');accept(out,key,value,kind);}
  return out;
}
export function formMediaType(header){return String(header||'').split(';',1)[0].trim().toLowerCase();}
export function enquiryEnvelope(request){
  const h=request.headers;
  if(h.get('sec-fetch-site')==='cross-site')return 403;
  const coding=h.get('content-encoding');if(coding&&coding.toLowerCase()!=='identity')return 415;
  const length=h.get('content-length');
  if(length!==null&&(!/^\d{1,10}$/.test(length)||Number(length)>20480))return 413;
  return 0;
}
