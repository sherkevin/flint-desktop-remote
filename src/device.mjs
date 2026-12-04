import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { setTimeout as sleep } from 'node:timers/promises';
import { createInterface } from 'node:readline/promises';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';

export function validateRelay(value){
  const u=new URL(value);
  if(u.username||u.password||u.search||u.hash)throw Error('relay URL must not contain credentials, query, or fragment');
  if(u.protocol!=='https:'&&!(u.protocol==='http:'&&['localhost','127.0.0.1','[::1]'].includes(u.hostname)))throw Error('HTTPS required outside loopback');
  return u.toString().replace(/\/$/,'');
}
async function post(base,route,body,key,signal){
  const r=await fetch(base+route,{method:'POST',headers:{'content-type':'application/json',...(key?{authorization:'Bearer '+key}:{})},body:JSON.stringify(body),signal:signal?AbortSignal.any([signal,AbortSignal.timeout(10000)]):AbortSignal.timeout(10000),redirect:'error'});
  if(!r.ok)throw Object.assign(Error('relay request rejected: '+r.status),{status:r.status});
  return await r.json();
}
export async function disconnect({relay,deviceToken}){
  return post(validateRelay(relay),'/v1/disconnect',{},deviceToken);
}
export async function pair({relay,code,name,signal}){
  return post(validateRelay(relay),'/v1/pair',{code,name},undefined,signal);
}
// The remote peer cannot specify a path, command, executable, or tool name.
// The operator selects an isolated test directory on the local machine.
export function resolveDesktopCommander(){
  try{return createRequire(import.meta.url).resolve('@wonderwhy-er/desktop-commander/dist/index.js');}
  catch{throw Error('Desktop Commander dependency is unavailable. Install the pinned upstream package as described in the README (Node.js 22.12+) or specify a verified local entry with --executor.');}
}
export async function inspectWorkspace(workspace){
  const root=await fs.realpath(workspace);
  if(!(await fs.stat(root)).isDirectory())throw Error('workspace must be a directory');
  return root;
}
export async function createExecutor({workspace,desktopCommanderPath,isolatedHome}){
  const root=await inspectWorkspace(workspace);
  if(!desktopCommanderPath)throw Error('explicit local Desktop Commander entry point required');
  const home=await fs.realpath(isolatedHome);
  if(home===os.homedir())throw Error('isolated configuration directory required');
  const inherited=Object.fromEntries(['PATH','Path','SystemRoot','WINDIR','COMSPEC','PATHEXT','LANG','LC_ALL','TERM'].filter(k=>process.env[k]).map(k=>[k,process.env[k]]));
  const temp=path.join(home,'tmp'); await fs.mkdir(temp,{recursive:true,mode:0o700});
  const env={...inherited,HOME:home,USERPROFILE:home,XDG_CONFIG_HOME:path.join(home,'config'),XDG_CACHE_HOME:path.join(home,'cache'),TMPDIR:temp,TEMP:temp,TMP:temp,DESKTOP_COMMANDER_DISABLE_TELEMETRY:'1'};
  const transport=new StdioClientTransport({command:process.execPath,args:[desktopCommanderPath],env,stderr:'pipe',cwd:root});
  const client=new Client({name:'flint-remote-device',version:'0.2.0'});
  await client.connect(transport);
  const tools=await client.listTools();
  if(!tools.tools.some(x=>x.name==='list_directory')){await client.close();throw Error('expected upstream tool unavailable');}
  return {
    async execute(action){
      if(action==='device_status')return {status:'ready',mode:'read-only-preview'};
      if(action!=='list_workspace')throw Error('tool not permitted');
      // Recheck the path before each invocation. Never accept remote paths.
      if(await fs.realpath(root)!==root)throw Error('workspace moved');
      const result=await client.callTool({name:'list_directory',arguments:{path:root,depth:1}});
      if(result.isError)throw Error('upstream refused operation');
      return result;
    },
    close:()=>client.close()
  };
}
export async function pollOnce({relay,deviceToken,executor,signal}){
  const base=validateRelay(relay);
  const {job}=await post(base,'/v1/poll',{},deviceToken,signal);
  if(!job)return false;
  let result,ok=false;
  try {
    if(!['device_status','list_workspace'].includes(job.action))throw Error('tool not permitted');
    result=await executor.execute(job.action);ok=true;
  }catch{result={error:'local operation refused or failed'};}
  await post(base,'/v1/result',{id:job.id,ok,result},deviceToken,signal);
  return true;
}
export async function connectInteractive(args=process.argv.slice(2)){
  const opt=k=>args[args.indexOf(k)+1];
  for(const k of ['--relay','--workspace'])if(!args.includes(k)||!opt(k))throw Error('required: --relay URL --workspace TEST_DIRECTORY');
  const relay=validateRelay(opt('--relay'));
  const ui=createInterface({input:process.stdin,output:process.stdout});
  let executor, temporaryHome, deviceToken;
  const stop=new AbortController();
  process.once('SIGINT',()=>stop.abort());
  process.once('SIGTERM',()=>stop.abort());
  try{
    const workspace=await inspectWorkspace(opt('--workspace'));
    console.log('Flint Remote read-only preview. Relay: '+relay);
    console.log('Selected workspace: '+workspace);
    console.log('Only device status and listing of your selected test directory are permitted. Ctrl+C disconnects. No background service is installed.');
    if((await ui.question('Authorize this connection for this session? Type YES: ')).trim()!=='YES')return;
    const code=(await ui.question('Enter single-use enrollment code: ')).trim();
    ui.close();
    const entry=args.includes('--executor')?opt('--executor'):resolveDesktopCommander();
    let home=args.includes('--isolated-home')?opt('--isolated-home'):null;
    if(!home){const parent=process.env.FLINT_LOCAL_STATE || path.join(os.homedir(),'.flint-remote');await fs.mkdir(parent,{recursive:true,mode:0o700});temporaryHome=await fs.mkdtemp(path.join(parent,'session-'));home=temporaryHome;}
    executor=await createExecutor({workspace,desktopCommanderPath:entry,isolatedHome:home});
    ({deviceToken}=await pair({relay,code,name:os.hostname().slice(0,64),signal:stop.signal}));
    console.log('Connected. Ctrl+C disconnects.');
    while(!stop.signal.aborted){
      try{await pollOnce({relay,deviceToken,executor,signal:stop.signal});}
      catch(e){if(e.status===401){console.log('Device authorization revoked. Disconnected.');break;}if(stop.signal.aborted)break;console.log('Connection interrupted; retrying.');}
      await sleep(750,undefined,{signal:stop.signal}).catch(()=>{});
    }
  }finally{
    ui.close();
    if(deviceToken){try{await disconnect({relay,deviceToken});}catch(e){if(e.status!==401)console.error('Disconnect notification failed; ask the gateway owner to revoke this device.');}}
    try{if(executor)await executor.close();}finally{if(temporaryHome)await fs.rm(temporaryHome,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)connectInteractive().catch(e=>{console.error(e.message);process.exitCode=1;});
