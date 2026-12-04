import test from 'node:test';
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { createGateway } from '../src/gateway.mjs';

const key = () => randomBytes(32).toString('hex');
async function fixture(fn) {
  const adminToken = key(), controllerToken = key();
  const server = createGateway({adminToken,controllerToken});
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  const url = 'http://127.0.0.1:'+server.address().port;
  async function post(route,body,token) {
    const r = await fetch(url+route,{method:'POST',headers:{'content-type':'application/json',...(token?{authorization:'Bearer '+token}:{})},body:JSON.stringify(body)});
    return {status:r.status,body:await r.json()};
  }
  async function enroll(name) {
    const code = (await post('/v1/enrollment',{},adminToken)).body.code;
    const result = await post('/v1/pair',{code,name});
    assert.equal(result.status,201);
    return result.body;
  }
  try { await fn({post,enroll,adminToken,controllerToken}); }
  finally { await new Promise(resolve=>server.close(resolve)); }
}

test('device credential cannot manage devices or enroll peers',async()=>{
  await fixture(async({post,enroll,adminToken,controllerToken})=>{
    const a=await enroll('synthetic-a'),b=await enroll('synthetic-b');
    assert.notEqual(a.deviceToken,b.deviceToken);
    assert.equal((await post('/v1/devices',{},a.deviceToken)).status,401);
    assert.equal((await post('/v1/enrollment',{},a.deviceToken)).status,401);
    assert.equal((await post('/v1/revoke',{deviceId:b.deviceId},a.deviceToken)).status,401);
    assert.equal((await post('/v1/revoke',{deviceId:b.deviceId},controllerToken)).status,401);
    assert.equal((await post('/v1/result',{id:'unassigned',ok:true,result:{}},a.deviceToken)).status,404);
    assert.equal((await post('/v1/poll',{},b.deviceToken)).status,200);
    assert.equal((await post('/v1/revoke',{deviceId:a.deviceId},adminToken)).status,200);
    assert.equal((await post('/v1/poll',{},a.deviceToken)).status,401);
    assert.equal((await post('/v1/poll',{},b.deviceToken)).status,200);
    const listing=await post('/v1/devices',{},adminToken);
    assert.deepEqual(listing.body.devices.map(d=>d.id),[b.deviceId]);
    assert.ok(!JSON.stringify(listing.body).includes(b.deviceToken));
  });
});

test('enrollment expires and invalid input is rejected',async()=>{
  await fixture(async({post,adminToken})=>{
    const {code}= (await post('/v1/enrollment',{},adminToken)).body;
    assert.equal((await post('/v1/pair',{code,name:''})).status,400);
    assert.equal((await post('/v1/pair',{code:'invalid',name:'synthetic'})).status,403);
    const now=Date.now;
    try{
      const fixed=now();
      Date.now=()=>fixed+301000;
      assert.equal((await post('/v1/pair',{code,name:'expired'})).status,403);
    }finally{Date.now=now;}
  });
});

test('disconnect revokes its own session and does not revoke another device',async()=>{
  await fixture(async({post,enroll,adminToken})=>{
    const a=await enroll('synthetic-a'),b=await enroll('synthetic-b');
    assert.equal((await post('/v1/disconnect',{},a.deviceToken)).status,200);
    assert.equal((await post('/v1/poll',{},a.deviceToken)).status,401);
    assert.equal((await post('/v1/poll',{},b.deviceToken)).status,200);
    assert.deepEqual((await post('/v1/devices',{},adminToken)).body.devices.map(d=>d.id),[b.deviceId]);
    assert.equal((await post('/v1/disconnect',{},adminToken)).status,401);
  });
});

test('revoked and disconnected device records do not exhaust capacity',async()=>{
  await fixture(async({post,enroll,adminToken})=>{
    for(let i=0;i<35;i++){
      const a=await enroll('synthetic-'+i);
      const result=i%2===0
        ? await post('/v1/disconnect',{},a.deviceToken)
        : await post('/v1/revoke',{deviceId:a.deviceId},adminToken);
      assert.equal(result.status,200);
    }
    assert.deepEqual((await post('/v1/devices',{},adminToken)).body.devices,[]);
  });
});

test('dashboard serves static content without exposing credentials and refuses foreign origins',async()=>{
  const adminToken=key(),controllerToken=key();
  const server=createGateway({adminToken,controllerToken});
  server.listen(0,'127.0.0.1');await once(server,'listening');
  const base='http://127.0.0.1:'+server.address().port;
  try{
    const response=await fetch(base+'/');
    assert.equal(response.status,200);
    assert.match(response.headers.get('content-security-policy'),/frame-ancestors 'none'/);
    assert.equal(response.headers.get('cache-control'),'no-store');
    const html=await response.text();
    assert.match(html,/Flint Remote/);
    assert.ok(!html.includes(adminToken));
    assert.ok(!html.includes(controllerToken));
    assert.equal((await fetch(base+'/assets/dashboard.js')).status,200);
    assert.equal((await fetch(base+'/assets/dashboard.css')).status,200);
    assert.equal((await fetch(base+'/v1/devices',{method:'POST',headers:{origin:'https://foreign.example','content-type':'application/json',authorization:'Bearer '+adminToken},body:'{}'})).status,403);
    assert.equal((await fetch(base+'/v1/devices',{method:'POST',headers:{'content-type':'application/json'},body:'{}'})).status,401);
  }finally{await new Promise(resolve=>server.close(resolve));}
});
