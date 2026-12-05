// Limited JSON grammar for commercial browser requests. Do not use on signed webhook bodies.
export function boundedCommerceJson(text){
 if(typeof text!=='string'||text.length>16384)throw new Error('json-size');
 let i=0,nodes=0;
 const token=/"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null/y;
 const space=()=>{while(i<text.length&&/[ \t\r\n]/.test(text[i]))i++;};
 const eat=(c)=>{space();if(text[i]===c){i++;return true;}return false;};
 const need=(c)=>{if(!eat(c))throw new Error('json-structure');};
 const scalar=()=>{space();token.lastIndex=i;const m=token.exec(text);if(!m)throw new Error('json-token');i=token.lastIndex;const v=JSON.parse(m[0]);if(typeof v==='number'&&!Number.isFinite(v))throw new Error('json-number');if(typeof v==='string'&&(v.length>4096||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\uD800-\uDFFF]/u.test(v)))throw new Error('json-string');return v;};
 function value(depth){
  if(++nodes>512||depth>8)throw new Error('json-complexity');
  if(eat('{')){
   const result=Object.create(null);if(eat('}'))return result;
   for(let k=0;k<64;k++){
    const key=scalar();if(typeof key!=='string'||key.length>80||['__proto__','constructor','prototype'].includes(key)||Object.hasOwn(result,key))throw new Error('json-key');
    need(':');result[key]=value(depth+1);if(eat('}'))return result;need(',');
   }throw new Error('json-fields');
  }
  if(eat('[')){
   const result=[];if(eat(']'))return result;
   for(let k=0;k<64;k++){result.push(value(depth+1));if(eat(']'))return result;need(',');}throw new Error('json-array');
  }
  return scalar();
 }
 const out=value(0);space();if(i!==text.length||out===null||Array.isArray(out)||typeof out!=='object')throw new Error('json-root');return out;
}
