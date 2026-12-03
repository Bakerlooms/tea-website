import { shippingRatesPayload } from '../lib/shipping';

export const prerender = true;

export async function GET() {
  return new Response(JSON.stringify(shippingRatesPayload()), {
    headers: { 'content-type': 'application/json; charset=utf-8' },
  });
}