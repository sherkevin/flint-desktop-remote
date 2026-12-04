import test from 'node:test';
import assert from 'node:assert/strict';
import {accountUrl,statusApi} from '../src/status-client.mjs';
const base='https://example.test/account/';
test('status client accepts only clean HTTPS origins',()=>{
  assert.throws(()=>accountUrl('http://example.test/account/'));
  assert.throws(()=>accountUrl('https://user:pass@example.test/'));
  assert.throws(()=>accountUrl('https://example.test/?secret=x'));
  assert.equal(accountUrl('https://example.test/account').href,base);
});
test('status registration requires explicit consent and transmits only declared fields',async()=>{
  let requests=[];
  const api=statusApi(base,{fetcher:async(url,opts)=>{
    requests.push({url:url.href,opts});
    return new Response(JSON.stringify({scope:'status-only',status_key:'x'.repeat(43),expires_in:28800,device_id:'synthetic-id'}),{status:201});
  }});
  await assert.rejects(api.register({code:'test',label:'test',platform:'Linux',consent:false}),/consent/);
  assert.equal(requests.length,0);
  await api.register({code:'synthetic',label:'test',platform:'Linux',consent:true,secret:'not-sent'});
  assert.equal(requests[0].url,base+'api/status/register/');
  assert.equal(requests[0].opts.redirect,'error');
  assert.deepEqual(JSON.parse(requests[0].opts.body),{code:'synthetic',label:'test',platform:'Linux',consent:true});
});
test('heartbeat has empty payload and rejects responses containing additional fields',async()=>{
  let calls=[];
  let response={status:'ok',scope:'status-only'};
  const api=statusApi(base,{fetcher:async(url,opts)=>{
    calls.push({url:url.href,body:JSON.parse(opts.body),auth:opts.headers.authorization});
    return new Response(JSON.stringify(response));
  }});
  await api.heartbeat('synthetic');
  assert.deepEqual(calls[0],{url:base+'api/status/heartbeat/',body:{},auth:'Bearer synthetic'});
  response={...response,action:'unexpected'};
  await assert.rejects(api.heartbeat('synthetic'),/Unexpected/);
});
test('revoked status credential is rejected',async()=>{
  const api=statusApi(base,{fetcher:async()=>new Response('{}',{status:401})});
  await assert.rejects(api.heartbeat('synthetic'),e=>e.status===401);
});
test('explicit status probe acknowledges only an empty fixed challenge',async()=>{
  const id='12345678-1234-1234-1234-123456789012';
  const seen=[];
  const api=statusApi('https://example.test/account/',{fetcher:async(url,options)=>{
    seen.push({url:url.href,body:JSON.parse(options.body)});
    return new Response(JSON.stringify(url.pathname.endsWith('/reply/')?{status:'acknowledged'}:{probe_id:id}));
  }});
  assert.equal(await api.probeOnce('synthetic'),true);
  assert.equal(seen.length,2);
  assert.deepEqual(seen.map(x=>x.body),[{},{}]);
  assert.ok(seen[1].url.endsWith('/probe/'+id+'/reply/'));
  const bad=statusApi('https://example.test/account/',{fetcher:async()=>new Response(JSON.stringify({probe_id:id,extra:'not allowed'}))});
  await assert.rejects(bad.probeOnce('synthetic'),/Unexpected/);
});
