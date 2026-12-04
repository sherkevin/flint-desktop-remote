import http from 'node:http';
import { readFileSync } from 'node:fs';
import { randomBytes, createHash, timingSafeEqual, randomUUID } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/streamableHttp.js';
import { ListToolsRequestSchema, CallToolRequestSchema } from '@modelcontextprotocol/sdk/types.js';
const digest = x => createHash('sha256').update(x).digest();
const secret = () => randomBytes(32).toString('hex');
const same = (a,b) => typeof a === 'string' && typeof b === 'string' && timingSafeEqual(digest(a),digest(b));
const token = req => /^Bearer ([a-zA-Z0-9_-]{24,128})$/.exec(req.headers.authorization || '')?.[1];
const send = (res,status,data) => { if (!res.headersSent) res.writeHead(status,{'content-type':'application/json','cache-control':'no-store'}).end(JSON.stringify(data)); };
const dashboardAssets = new Map([
  ['/', ['text/html; charset=utf-8',readFileSync(new URL('./web/index.html',import.meta.url))]],
  ['/assets/dashboard.css',['text/css; charset=utf-8',readFileSync(new URL('./web/dashboard.css',import.meta.url))]],
  ['/assets/dashboard.js',['text/javascript; charset=utf-8',readFileSync(new URL('./web/dashboard.js',import.meta.url))]]
]);
const loopbackHost = /^(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?$/i;
const fail = (status,message) => Object.assign(new Error(message),{status});
async function readBody(req){
  if (!String(req.headers['content-type'] || '').startsWith('application/json')) throw fail(415,'JSON required');
  let chunks=[], n=0;
  for await(const chunk of req){ n+=chunk.length; if(n>65536) throw fail(413,'body too large'); chunks.push(chunk); }
  try { const b=JSON.parse(Buffer.concat(chunks)); if(!b || Array.isArray(b) || typeof b!=='object') throw Error(); return b; }
  catch{throw fail(400,'invalid JSON');}
}
const toolList=[
  {name:'list_devices',description:'List explicitly enrolled test devices.',inputSchema:{type:'object',properties:{},additionalProperties:false}},
  {name:'device_status',description:'Request a read-only status from the explicitly enrolled device.',inputSchema:{type:'object',properties:{deviceId:{type:'string'}},required:['deviceId'],additionalProperties:false}},
  {name:'list_workspace',description:'List only the dedicated test workspace chosen by the device owner; no arbitrary path.',inputSchema:{type:'object',properties:{deviceId:{type:'string'}},required:['deviceId'],additionalProperties:false}}
];
const content = (x,isError=false) => ({content:[{type:'text',text:JSON.stringify(x)}],...(isError?{isError:true}:{})});
export function createGateway({adminToken,controllerToken,timeoutMs=12000,audit=()=>{}}){
  if(!adminToken || !controllerToken || adminToken.length<32 || controllerToken.length<32 || same(adminToken,controllerToken)) throw Error('separate strong credentials required');
  const enrollments=new Map(), devices=new Map(), jobs=new Map();
  const log=(event,detail={})=>audit({at:new Date().toISOString(),event,...detail});
  const endJob=(j,err,val)=>{
    clearTimeout(j.timer); jobs.delete(j.id);
    err ? j.reject(err) : j.resolve(val);
  };
  function removeDevice(d,event){
    devices.delete(d.id);
    d.revoked=true; d.key='';
    for(const j of [...jobs.values()])if(j.deviceId===d.id)endJob(j,Error('device disconnected'));
    log(event,{deviceId:d.id});
  }
  function getDevice(req){
    const key=token(req); if(!key) throw fail(401,'device authorization required');
    const d=[...devices.values()].find(d=>!d.revoked && same(d.key,key));
    if(!d) throw fail(401,'device authorization invalid');
    d.lastSeen=Date.now(); return d;
  }
  function enqueue(id,action){
    const d=devices.get(id);
    if(!d || d.revoked || Date.now()-d.lastSeen>30000) throw Error('device unavailable');
    if([...jobs.values()].some(j=>j.deviceId===id)) throw Error('device busy');
    return new Promise((resolve,reject)=>{
      const idj=randomUUID(), j={id:idj,deviceId:id,action,state:'queued',resolve,reject};
      j.timer=setTimeout(()=>endJob(j,Error('device request expired')),timeoutMs);
      jobs.set(idj,j); log('request',{deviceId:id,requestId:idj,action});
    });
  }
  function mcp(){
    const s=new Server({name:'flint-remote-preview',version:'0.2.0'},{capabilities:{tools:{}}});
    s.setRequestHandler(ListToolsRequestSchema,async()=>({tools:toolList}));
    s.setRequestHandler(CallToolRequestSchema,async({params})=>{
      try{
        if(params.name==='list_devices')return content([...devices.values()].filter(d=>!d.revoked).map(d=>({id:d.id,name:d.name,online:Date.now()-d.lastSeen<30000})));
        if(!['device_status','list_workspace'].includes(params.name))return content({error:'tool not permitted'},true);
        const args=params.arguments||{};
        if(typeof args.deviceId!=='string'||Object.keys(args).length!==1)return content({error:'deviceId only'},true);
        return content(await enqueue(args.deviceId,params.name));
      }catch(e){return content({error:e.message},true);}
    });
    return s;
  }
  const server=http.createServer(async(req,res)=>{
    try{
      if(!loopbackHost.test(req.headers.host||''))throw fail(403,'loopback host required');
      if(req.headers.origin && req.headers.origin!=='http://'+req.headers.host)throw fail(403,'origin not permitted');
      const pathname=new URL(req.url,'http://localhost').pathname;
      if(req.method==='GET' && dashboardAssets.has(pathname)){
        const [type,body]=dashboardAssets.get(pathname);
        res.writeHead(200,{
          'content-type':type,'cache-control':'no-store','x-content-type-options':'nosniff',
          'referrer-policy':'no-referrer','x-frame-options':'DENY',
          'content-security-policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        }).end(body);return;
      }
      if(pathname==='/health' && req.method==='GET')return send(res,200,{status:'ready',mode:'local-read-only-preview'});
      if(pathname==='/mcp'){
        if(!same(token(req),controllerToken))throw fail(401,'controller authorization required');
        if(req.method!=='POST')return send(res,405,{error:'POST required'});
        const body=await readBody(req);
        const s=mcp(), transport=new StreamableHTTPServerTransport({sessionIdGenerator:undefined,enableJsonResponse:true});
        res.once('close',()=>{void transport.close();void s.close();});
        await s.connect(transport);
        await transport.handleRequest(req,res,body);return;
      }
      if(req.method!=='POST')return send(res,405,{error:'POST required'});
      if(pathname==='/v1/enrollment'){
        if(!same(token(req),adminToken))throw fail(401,'admin authorization required');
        for(const [k,v] of enrollments)if(v.expires<Date.now())enrollments.delete(k);
        if(enrollments.size>=10)throw fail(429,'enrollment limit');
        const code=secret(); enrollments.set(code,{expires:Date.now()+5*60*1000});
        log('enrollment_created'); return send(res,201,{code,expiresIn:300});
      }
      if(pathname==='/v1/pair'){
        const b=await readBody(req), e=typeof b.code==='string'&&enrollments.get(b.code);
        if(!e||e.expires<Date.now())throw fail(403,'enrollment invalid or expired');
        if(typeof b.name!=='string'||b.name.length<1||b.name.length>64)throw fail(400,'invalid device name');
        if(devices.size>=32)throw fail(429,'device limit');
        enrollments.delete(b.code);
        const id=randomUUID(),key=secret();
        devices.set(id,{id,key,name:b.name,lastSeen:Date.now(),revoked:false});
        log('paired',{deviceId:id});return send(res,201,{deviceId:id,deviceToken:key});
      }
      if(pathname==='/v1/devices'){
        if(!same(token(req),adminToken))throw fail(401,'admin authorization required');
        return send(res,200,{devices:[...devices.values()].filter(d=>!d.revoked).map(d=>({id:d.id,name:d.name,online:Date.now()-d.lastSeen<30000}))});
      }
      if(pathname==='/v1/revoke'){
        if(!same(token(req),adminToken))throw fail(401,'admin authorization required');
        const b=await readBody(req),d=devices.get(b.deviceId);
        if(!d)throw fail(404,'device not found');
        removeDevice(d,'revoked');return send(res,200,{revoked:true});
      }
      if(pathname==='/v1/disconnect'){
        const d=getDevice(req);removeDevice(d,'disconnected');
        return send(res,200,{disconnected:true});
      }
      if(pathname==='/v1/poll'){
        const d=getDevice(req);
        const j=[...jobs.values()].find(j=>j.deviceId===d.id&&j.state==='queued');
        if(j){j.state='leased';return send(res,200,{job:{id:j.id,action:j.action}});}
        return send(res,200,{job:null});
      }
      if(pathname==='/v1/result'){
        const d=getDevice(req),b=await readBody(req),j=jobs.get(b.id);
        if(!j||j.deviceId!==d.id||j.state!=='leased')throw fail(404,'job invalid');
        log('result',{deviceId:d.id,requestId:j.id,ok:b.ok===true});
        endJob(j,b.ok===true?null:Error('device operation declined or failed'),b.result);
        return send(res,200,{accepted:true});
      }
      return send(res,404,{error:'not found'});
    }catch(e){send(res,e.status||500,{error:e.status?e.message:'internal error'});}
  });
  server.requestTimeout=20000; server.headersTimeout=10000;
  server.on('close',()=>{for(const j of [...jobs.values()])endJob(j,Error('gateway stopped'));});
  return server;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const server=createGateway({adminToken:process.env.FLINT_ADMIN_TOKEN,controllerToken:process.env.FLINT_CONTROLLER_TOKEN,audit:x=>console.log(JSON.stringify(x))});
  server.listen(Number(process.env.PORT||8787),'127.0.0.1',()=>console.log('Local-only read-only preview ready'));
}
