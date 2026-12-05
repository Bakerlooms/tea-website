// Offline test of the actual order-writing SQL and atomic duplicate protection.
// Uses Node's built-in SQLite, no live database or payment-provider calls.
import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
const migration = name=>readFileSync(new URL('../database/schema/'+name,import.meta.url),'utf8');
test('additive schema and payment uniqueness',()=>{
 const db=new DatabaseSync(':memory:');db.exec(migration('001_orders.sql'));db.exec(migration('004_checkout.sql'));db.exec(migration('004_checkout.sql'));
 db.prepare("INSERT INTO checkout_sessions(token,provider_order_id,snapshot,amount_paise,mode,state) VALUES(?,?,?,?,?,?)").run('t','order_1','{}',100,'test','ready');
 assert.throws(()=>db.prepare("INSERT INTO checkout_sessions(token,provider_order_id,snapshot,amount_paise,mode,state) VALUES(?,?,?,?,?,?)").run('t2','order_1','{}',100,'test','ready'));
 assert.equal(db.prepare('SELECT count(*) n FROM checkout_sessions').get().n,1); db.close();
});
