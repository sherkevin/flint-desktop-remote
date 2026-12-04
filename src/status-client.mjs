#!/usr/bin/env node
/*
MIT License

Copyright (c) 2026 Flint Remote contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
/**
 * Flint Remote status client. Sends only a user-selected label, OS family,
 * and empty heartbeats. Does not accept or execute commands, read files,
 * start background services, or persist credentials.
 */
import {createInterface} from 'node:readline/promises';
import {setTimeout as delay} from 'node:timers/promises';
import {pathToFileURL} from 'node:url';

export const DEFAULT_ACCOUNT_URL='https://flintw.com/tools/flint-remote/account/';

export function accountUrl(input){
  const u=new URL(input);
  if(u.protocol!=='https:' || u.username || u.password || u.search || u.hash)
    throw new Error('A clean HTTPS account URL is required');
  u.pathname=u.pathname.replace(/\/+$/,'')+'/';
  return u;
}

export function statusApi(base,{fetcher=globalThis.fetch}={}){
  const root=accountUrl(base);
  async function post(action,data,key,signal){
    const url=new URL('api/status/'+action+'/',root);
    const response=await fetcher(url,{
      method:'POST',
      headers:{'content-type':'application/json',...(key?{authorization:'Bearer '+key}:{})},
      body:JSON.stringify(data),
      redirect:'error',cache:'no-store',
      signal:signal?AbortSignal.any([signal,AbortSignal.timeout(10000)]):AbortSignal.timeout(10000)
    });
    if(!response.ok) {
      const e=new Error('Status request rejected (HTTP '+response.status+')');
      e.status=response.status;throw e;
    }
    const result=await response.json();
    if(!result || typeof result!=='object')throw new Error('Invalid status response');
    return result;
  }
  return {
    async register({code,label,platform,consent,allowProbe=false},signal){
      if(consent!==true)throw new Error('Explicit local consent is required');
      const r=await post('register',{code,label,platform,consent,...(allowProbe===true?{allow_probe:true}:{})},null,signal);
      if(Object.keys(r).length!==4||r.scope!=='status-only'||typeof r.status_key!=='string'||r.status_key.length<32||r.status_key.length>64||
         !Number.isInteger(r.expires_in)||r.expires_in<1||r.expires_in>28800||
         typeof r.device_id!=='string')throw new Error('Invalid status registration response');
      return r;
    },
    async heartbeat(key,signal){
      const r=await post('heartbeat',{},key,signal);
      if(r.scope!=='status-only'||r.status!=='ok'||Object.keys(r).length!==2)
        throw new Error('Unexpected status response; stopping');
    },
    async probeOnce(key,signal){
      const r=await post('probe',{},key,signal);
      if(Object.keys(r).length!==1||!Object.hasOwn(r,'probe_id')||
         (r.probe_id!==null&&(typeof r.probe_id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(r.probe_id))))
        throw new Error('Unexpected status response; stopping');
      if(r.probe_id===null)return false;
      // A fixed presence acknowledgement. Nothing from the network is executed.
      let ack;try{ack=await post('probe/'+r.probe_id+'/reply',{},key,signal);}catch(e){if(e.status===404)return false;throw e;}
      if(ack.status!=='acknowledged'||Object.keys(ack).length!==1)throw new Error('Unexpected status response; stopping');
      return true;
    },
    async disconnect(key){
      await post('disconnect',{},key);
    }
  };
}

const platformName=()=>({win32:'Windows',linux:'Linux',darwin:'macOS'}[process.platform]||'Other');

export async function main(args=process.argv.slice(2)){
  if(args.includes('--help')||args.includes('-h')){
    console.log('Flint Remote — device status only\nUsage: node status-client.mjs [--account HTTPS_URL] [--probe]\nNo remote commands, file access, background service or stored device key.');
    return;
  }
  const wantProbe=args.includes('--probe');
  args=args.filter(x=>x!=='--probe');
  if(args.length && (args.length!==2||args[0]!=='--account'))throw new Error('Use --help for usage');
  const url=accountUrl(args[1]||DEFAULT_ACCOUNT_URL);
  const api=statusApi(url);
  const rl=createInterface({input:process.stdin,output:process.stdout});
  const ac=new AbortController();
  const stop=()=>ac.abort();
  process.once('SIGINT',stop);process.once('SIGTERM',stop);
  let key;
  try{
    console.log('Flint Remote — status-only registration\nAccount service: '+url.href);
    console.log('Only your selected label, OS family and last-seen time are shared.\nNo command execution, file access or persistent service. Ctrl+C stops.');
    if((await rl.question('Authorize status reporting on this device? Type YES: ',{signal:ac.signal})).trim()!=='YES')return;
    const allowProbe=wantProbe&&(await rl.question('Also allow fixed live presence checks during this session (no commands or files)? Type YES: ',{signal:ac.signal})).trim()==='YES';
    const label=(await rl.question('Device label (not your personal information): ',{signal:ac.signal})).trim();
    if(!label||label.length>80)throw new Error('Device label must contain 1–80 characters');
    const code=(await rl.question('Paste your one-time status registration code: ',{signal:ac.signal})).trim();
    if(!/^[A-Za-z0-9_-]{32,64}$/.test(code))throw new Error('Invalid registration code');
    rl.close();
    const result=await api.register({code,label,platform:platformName(),consent:true,allowProbe},ac.signal);
    key=result.status_key;
    const deadline=Date.now()+result.expires_in*1000;
    console.log('Status registration active. Refresh your account page to see online status.');
    let nextHeartbeat=Date.now()+30000;
    while(!ac.signal.aborted&&Date.now()<deadline){
      await delay(Math.min(allowProbe?3000:30000,Math.max(0,deadline-Date.now())),undefined,{signal:ac.signal}).catch(()=>{});
      if(ac.signal.aborted||Date.now()>=deadline)break;
      try{
        if(Date.now()>=nextHeartbeat){await api.heartbeat(key,ac.signal);nextHeartbeat=Date.now()+30000;}
        if(allowProbe&&await api.probeOnce(key,ac.signal))console.log('Live presence check acknowledged.');
      }
      catch(e){
        if(ac.signal.aborted)break;
        if(e.status===401||e.status===403){console.log('Status session ended or was revoked.');break;}
        if(!e.status && e.message.includes('Unexpected status response'))throw e;
        console.log('Status update unavailable; will retry while this foreground session is active.');
      }
    }
  }finally{
    rl.close();
    if(key){try{await api.disconnect(key);}catch{}}
    process.removeListener('SIGINT',stop);process.removeListener('SIGTERM',stop);
    console.log('Status client stopped.');
  }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  main().catch(e=>{if(e.name!=='AbortError'){console.error(e.message);process.exitCode=1;}});
}
