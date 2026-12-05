// Superseded Razorpay endpoint. Cashfree integration is deferred until launch.
export const prerender = false;
export function POST() {
  return new Response(JSON.stringify({ok:false,code:'payments-disabled',message:'Online payments are not enabled.'}),{status:503,headers:{'content-type':'application/json; charset=utf-8','cache-control':'no-store'}});
}
