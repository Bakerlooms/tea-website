import {test} from 'node:test';import assert from 'node:assert/strict';import path from 'node:path';import {safeAsset} from './bakerlooms-browser-audit.mjs';
test('bounded local asset paths',()=>{const r=path.resolve('dist/client');assert.equal(safeAsset(r,'/'),path.join(r,'index.html'));assert.equal(safeAsset(r,'/_astro/main.js'),path.join(r,'_astro/main.js'));for(const x of ['/api/health/','/keystatic/','/cart/','/.dev.vars','/foo/%2e%2e/.env','/unknown.exe'])assert.equal(safeAsset(r,x),null)});

import {browserFailure,resolverRules} from './bakerlooms-browser-audit.mjs';
test('fixed failure stage and explicit loopback exclusion',()=>{assert.equal(browserFailure('NAVIGATION'),'BL-BROWSER-NAVIGATION');assert.ok(resolverRules.includes('EXCLUDE 127.0.0.1'));assert.ok(resolverRules.includes('MAP * ~NOTFOUND'));});
