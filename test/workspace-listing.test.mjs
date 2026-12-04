import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {bindWorkspace,statusApi} from '../src/status-client.mjs';
import {controllerApi,createControllerServer} from '../src/controller-mcp.mjs';
import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js';

test('local directory binding returns bounded immediate names only',async()=>{
  const tmp=await fs.mkdtemp(path.join(await fs.realpath(os.tmpdir()),'flint-listing-test-'));
  try{
    const root=path.join(tmp,'share');
    await fs.mkdir(root);
    await fs.writeFile(path.join(root,'sample.txt'),'Never transmitted file contents');
    await fs.mkdir(path.join(root,'docs'));
    await fs.writeFile(path.join(root,'docs','nested.txt'),'not recursive');
    await fs.writeFile(path.join(root,'.hidden'),'not shared');
    try{await fs.symlink(path.join(tmp,'private'),path.join(root,'alias'),'junction');}catch{}
    const binding=await bindWorkspace(root);
    assert.deepEqual(await binding.read(),{available:true,truncated:false,entries:[{name:'docs',kind:'directory'},{name:'sample.txt',kind:'file'}]});
    await fs.rename(root,path.join(tmp,'original'));
    await fs.mkdir(root);
    await assert.rejects(binding.read(),/changed/);
    await assert.rejects(bindWorkspace(path.parse(root).root));
  }finally{await fs.rm(tmp,{recursive:true,force:true,maxRetries:5,retryDelay:100});}
});
test('workspace client rejects arbitrary network fields before reading the directory',async()=>{
  const id='12345678-1234-1234-1234-123456789012';
  let readCount=0;
  const bad=statusApi('https://example.test/account/',{fetcher:async()=>new Response(JSON.stringify({request_id:id,path:'/'}))});
  await assert.rejects(bad.workspaceOnce('synthetic',async()=>{readCount++;}),/Unexpected/);
  assert.equal(readCount,0);
  const seen=[];
  const data={available:true,truncated:false,entries:[{name:'sample.txt',kind:'file'}]};
  const api=statusApi('https://example.test/account/',{fetcher:async(url,options)=>{
    seen.push(JSON.parse(options.body));
    return new Response(JSON.stringify(url.pathname.endsWith('/reply/')?{status:'accepted'}:{request_id:id}));
  }});
  assert.equal(await api.workspaceOnce('synthetic',async()=>data),true);
  assert.deepEqual(seen,[{},data]);
});
test('MCP workspace tool takes only device ID and returns real bounded response shape',async()=>{
  const id='12345678-1234-1234-1234-123456789012';
  const listing='12345678-1234-1234-1234-123456789013';
  const calls=[];
  const api=controllerApi('https://example.test/account/','a'.repeat(43),{fetcher:async(url,options)=>{
    calls.push({url:url.href,method:options.method,body:options.body});
    return new Response(JSON.stringify(options.method==='POST'?{request_id:listing,expires_in:20}:{status:'responded',device_id:id,available:true,truncated:false,entries:[{name:'sample.txt',kind:'file'}]}));
  }});
  const server=createControllerServer(api,api.probe,api.workspace);
  const client=new Client({name:'synthetic-workspace',version:'1.0.0'});
  const [ct,st]=InMemoryTransport.createLinkedPair();
  try{
    await server.connect(st);await client.connect(ct);
    assert.deepEqual((await client.listTools()).tools.map(t=>t.name),['list_devices','check_device_connection','list_workspace']);
    const rejected=await client.callTool({name:'list_workspace',arguments:{device_id:id,path:'/'}});
    assert.equal(rejected.isError,true);
    assert.equal(calls.length,0);
    const result=await client.callTool({name:'list_workspace',arguments:{device_id:id}});
    assert.deepEqual(JSON.parse(result.content[0].text),{status:'responded',device_id:id,available:true,truncated:false,entries:[{name:'sample.txt',kind:'file'}]});
    assert.equal(calls[0].body,'{}');
  }finally{await client.close();await server.close();}
});
