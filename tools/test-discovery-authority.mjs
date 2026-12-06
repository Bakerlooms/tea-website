import test from 'node:test';
import assert from 'node:assert/strict';
import {articleSources,articleData} from '../src/lib/article-publishing.mjs';
test('article citations accept public HTTPS links and deduplicate',()=>{
 const rows=[{label:' Source ',url:'https://example.org/paper'},{label:'Repeat',url:'https://example.org/paper'},{label:'Bad',url:'javascript:alert(1)'},{label:'Bad',url:'https://user:secret@example.org/'},{label:'',url:'https://example.org/'},{label:'Bad',url:'http://example.org/'},{label:'Bad',url:'https://localhost/'},null];
 assert.deepEqual(articleSources(rows),[{label:'Source',url:'https://example.org/paper'}]);
 assert.deepEqual(articleData({data:{title:'Tea',sources:rows}},'https://bakerlooms.com/articles/tea/',null).citation,['https://example.org/paper']);
});
test('optional absent citations are omitted',()=>{assert.equal(articleData({data:{title:'Tea'}},'https://bakerlooms.com/articles/tea/',null).citation,undefined);});
