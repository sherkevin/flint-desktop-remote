import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
test('static product page references bundled assets and valid section anchors',async()=>{
  const html=await readFile(new URL('../site/index.html',import.meta.url),'utf8');
  const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(new Set(ids).size,ids.length);
  for(const match of html.matchAll(/href="#([^"]+)"/g))assert.ok(ids.includes(match[1]));
  for(const match of html.matchAll(/(?:src|href)="\.\/([^"]+\.(?:css|js))"/g)){
    assert.ok((await readFile(new URL('../site/'+match[1],import.meta.url))).length>0);
  }
  assert.match(html,/本地只读预览/);
  assert.match(html,/账号云后台仍待正式验收/);
});
test('Tools index retains the existing remote assistance link',async()=>{
  const html=await readFile(new URL('../site/tools-index/index.html',import.meta.url),'utf8');
  assert.match(html,/href="\.\/flint-remote\/"/);
  assert.match(html,/href="\.\/remote-helper\/"/);
});
