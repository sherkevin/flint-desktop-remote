import test from 'node:test';
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { setTimeout as sleep } from 'node:timers/promises';
import fs from 'node:fs/promises';
import path from 'node:path';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import { createGateway } from '../src/gateway.mjs';
import { pair, pollOnce, validateRelay, createExecutor } from '../src/device.mjs';
const secret=()=>randomBytes(32).toString('hex');
async function post(url,route,body,key){
  const r=await fetch(url+route,{method:'POST',headers:{'content-type':'application/json',...(key?{authorization:'Bearer '+key}:{})},body:JSON.stringify(body)});
  return {status:r.status,body:await r.json()};
}
test('transport policy',()=>{
  assert.throws(()=>validateRelay('http://example.org'));
  assert.throws(()=>validateRelay('https://user:pass@example.org'));
  assert.throws(()=>validateRelay('https://example.org/?token=abc'));
  assert.equal(validateRelay('http://127.0.0.1:8787/'),'http://127.0.0.1:8787');
});
test('authorized MCP roundtrip, one-time enrollment and revocation',async()=>{
  const adminToken=secret(),controllerToken=secret(),audit=[];
  const server=createGateway({adminToken,controllerToken,audit:e=>audit.push(e)});
  server.listen(0,'127.0.0.1');await once(server,'listening');
  const url='http://127.0.0.1:'+server.address().port;
  let client,executor,stop=false,loop,fixture;
  try{
    assert.equal((await post(url,'/v1/enrollment',{},controllerToken)).status,401);
    assert.equal((await post(url,'/mcp',{},adminToken)).status,401);
    const enrollment=await post(url,'/v1/enrollment',{},adminToken);
    assert.equal(enrollment.status,201);
    const {deviceId,deviceToken}=await pair({relay:url,code:enrollment.body.code,name:'test-vip'});
    assert.equal((await post(url,'/v1/pair',{code:enrollment.body.code,name:'replay'})).status,403);
    const upstream=process.env.FLINT_TEST_DC_ENTRY;
    if(upstream){
      await fs.mkdir('.runtime',{recursive:true,mode:0o700});
      fixture=await fs.mkdtemp(path.resolve('.runtime','fixture-'));
      const home=path.join(fixture,'home'),workspace=path.join(fixture,'workspace');
      await fs.mkdir(home,{mode:0o700});await fs.mkdir(workspace,{mode:0o700});
      await fs.writeFile(path.join(workspace,'flint-test.txt'),'synthetic test fixture\n');
      executor=await createExecutor({workspace,desktopCommanderPath:upstream,isolatedHome:home});
    }else executor={execute:async action=>({action,fixture:'flint-test.txt'}),close:async()=>{}};
    loop=(async()=>{while(!stop){try{await pollOnce({relay:url,deviceToken,executor});}catch(e){if(e.status===401)break;throw e;}await sleep(30);}})();
    client=new Client({name:'flint-test',version:'0.1.0'});
    await client.connect(new StreamableHTTPClientTransport(new URL(url+'/mcp'),{requestInit:{headers:{Authorization:'Bearer '+controllerToken}}}));
    const {tools}=await client.listTools();
    assert.deepEqual(tools.map(t=>t.name),['list_devices','device_status','list_workspace']);
    const listed=await client.callTool({name:'list_devices',arguments:{}});
    assert.match(JSON.stringify(listed),/test-vip/);
    const result=await client.callTool({name:'list_workspace',arguments:{deviceId}});
    assert.equal(result.isError,undefined);
    assert.match(JSON.stringify(result),/flint-test\.txt/);
    const prohibited=await client.callTool({name:'list_workspace',arguments:{deviceId,path:'/'}});
    assert.equal(prohibited.isError,true);
    assert.equal((await post(url,'/v1/poll',{},controllerToken)).status,401);
    assert.equal((await post(url,'/v1/revoke',{deviceId},adminToken)).status,200);
    assert.equal((await post(url,'/v1/poll',{},deviceToken)).status,401);
    const after=await client.callTool({name:'device_status',arguments:{deviceId}});
    assert.equal(after.isError,true);
    assert.ok(audit.some(e=>e.event==='revoked'));
    assert.ok(!JSON.stringify(audit).includes(deviceToken));
  }finally{
    stop=true;if(loop)await loop;if(client)await client.close();if(executor)await executor.close();
    await new Promise(resolve=>server.close(resolve));
    if(fixture)await fs.rm(fixture,{recursive:true,force:true,maxRetries:8,retryDelay:250});
  }
});

test('CLI creates private configuration without overwriting existing credentials',async()=>{
  const {spawnSync}=await import('node:child_process');
  await fs.mkdir('.runtime',{recursive:true,mode:0o700});
  const folder=await fs.mkdtemp(path.resolve('.runtime','cli-test-'));
  try{
    const run=()=>spawnSync(process.execPath,['src/cli.mjs','init','--state',folder],{encoding:'utf8'});
    const result=run();assert.equal(result.status,0,result.stderr);
    const cfgPath=path.join(folder,'gateway.json');
    const original=await fs.readFile(cfgPath,'utf8'), cfg=JSON.parse(original);
    assert.equal(cfg.adminToken.length,64);
    assert.equal(cfg.controllerToken.length,64);
    assert.notEqual(cfg.adminToken,cfg.controllerToken);
    assert.ok(!result.stdout.includes(cfg.adminToken));
    if(process.platform!=='win32')assert.equal((await fs.stat(cfgPath)).mode & 0o777,0o600);
    assert.notEqual(run().status,0);
    assert.equal(await fs.readFile(cfgPath,'utf8'),original);
  }finally{await fs.rm(folder,{recursive:true,force:true});}
});
