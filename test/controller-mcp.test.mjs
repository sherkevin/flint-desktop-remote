import test from 'node:test';
import assert from 'node:assert/strict';
import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js';
import {controllerApi,createControllerServer} from '../src/controller-mcp.mjs';
const synthetic='a'.repeat(43);
const device={id:'test-id',name:'Synthetic Windows',platform:'Windows',status:'online',last_seen:null};
test('controller reads only device status with distinct bearer scope',async()=>{
  let observed;
  const api=controllerApi('https://example.test/account/',synthetic,{fetcher:async(url,options)=>{
    observed={url:url.href,options};
    return new Response(JSON.stringify({scope:'device-status:read',devices:[{...device,private_field:'not-returned'}]}));
  }});
  assert.deepEqual(await api(),[device]);
  assert.equal(observed.url,'https://example.test/account/api/controller/devices/');
  assert.equal(observed.options.method,'GET');
  assert.equal(observed.options.redirect,'error');
  assert.equal(observed.options.headers.authorization,'Bearer '+synthetic);
  assert.throws(()=>controllerApi('http://example.test/',synthetic));
});
test('controller rejects expired grant and unexpected response',async()=>{
  const denied=controllerApi('https://example.test/',synthetic,{fetcher:async()=>new Response('{}',{status:401})});
  await assert.rejects(denied(),/401/);
  const bad=controllerApi('https://example.test/',synthetic,{fetcher:async()=>new Response(JSON.stringify({scope:'other',devices:[device]}))});
  await assert.rejects(bad(),/Unexpected/);
});
test('standard MCP client discovers only account device query and returns actual scoped result',async()=>{
  const server=createControllerServer(async()=>[device]);
  const client=new Client({name:'synthetic-test',version:'1.0.0'});
  const [clientTransport,serverTransport]=InMemoryTransport.createLinkedPair();
  try{
    await server.connect(serverTransport);await client.connect(clientTransport);
    const tools=(await client.listTools()).tools;
    assert.deepEqual(tools.map(t=>t.name),['list_devices']);
    const result=await client.callTool({name:'list_devices',arguments:{}});
    assert.deepEqual(JSON.parse(result.content[0].text),{scope:'device-status:read',devices:[device]});
    const forbidden=await client.callTool({name:'list_devices',arguments:{device_id:'another-account'}});
    assert.equal(forbidden.isError,true);
  }finally{await client.close();await server.close();}
});
test('live presence MCP tool returns only an acknowledgement for a registered device',async()=>{
  const id='12345678-1234-1234-1234-123456789012';
  const probe='12345678-1234-1234-1234-123456789013';
  const calls=[];
  const api=controllerApi('https://example.test/account/',synthetic,{fetcher:async(url,options)=>{
    calls.push({url:url.href,method:options.method,body:options.body});
    return new Response(JSON.stringify(options.method==='POST'?{probe_id:probe,expires_in:20}:{status:'responded',device_id:id,round_trip_ms:1700}));
  }});
  const server=createControllerServer(api,api.probe);
  const client=new Client({name:'synthetic-probe',version:'1.0.0'});
  const [ct,st]=InMemoryTransport.createLinkedPair();
  try{
    await server.connect(st);await client.connect(ct);
    assert.deepEqual((await client.listTools()).tools.map(t=>t.name),['list_devices','check_device_connection']);
    const result=await client.callTool({name:'check_device_connection',arguments:{device_id:id}});
    assert.deepEqual(JSON.parse(result.content[0].text),{status:'responded',device_id:id,round_trip_ms:1700});
    assert.equal(calls.length,2);
    assert.equal(calls[0].body,'{}');
    assert.equal(calls[1].method,'GET');
    const refused=await client.callTool({name:'check_device_connection',arguments:{device_id:id,extra:'not allowed'}});
    assert.equal(refused.isError,true);
    assert.equal(calls.length,2);
  }finally{await client.close();await server.close();}
});
