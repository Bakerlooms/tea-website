import { countRecentFromIp } from './db';

type Hit = { count: number; first: number };
const memory = new Map<string, Hit>();

export type RateVerdict = { allowed: boolean; used: number; limit: number };

export async function checkRateLimit(
  db: any | null,
  ipHash: string,
  limit: number,
  minutes: number
): Promise<RateVerdict> {
  if (db) {
    try {
      const used = await countRecentFromIp(db, ipHash, minutes);
      return { allowed: used < limit, used, limit };
    } catch { /* fall through to in-memory */ }
  }

  const windowMs = minutes * 60 * 1000;
  const now = Date.now();
  const key = ipHash || 'anonymous';
  const hit = memory.get(key);

  if (!hit || now - hit.first > windowMs) {
    memory.set(key, { count: 1, first: now });
    return { allowed: true, used: 1, limit };
  }
  hit.count += 1;
  memory.set(key, hit);
  if (memory.size > 5000) {
    for (const [k, v] of memory) if (now - v.first > windowMs) memory.delete(k);
  }
  return { allowed: hit.count <= limit, used: hit.count, limit };
}