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
  assert.match(html,/releases\/download\/v0\.2\.0-preview\.1\/flint-remote-device-preview-0\.2\.0\.tgz/);
  assert.match(html,/独立账号中心支持登录/);
  for(const os of ["windows","macos","linux"]){
    assert.ok(html.includes('data-platform-tab="'+os+'"'));
    assert.ok(html.includes('data-platform-panel="'+os+'"'));
  }
  assert.ok(html.includes("node .\\status-client.mjs"));
  assert.match(html,/href="\.\/status-client\.mjs"/);
  assert.match(html,/公网远程执行和生产级安全验收尚未完成/);
});
test('Tools index retains the existing remote assistance link',async()=>{
  const html=await readFile(new URL('../site/tools-index/index.html',import.meta.url),'utf8');
  assert.match(html,/href="\.\/flint-remote\/"/);
  assert.match(html,/href="\.\/remote-helper\/"/);
});
