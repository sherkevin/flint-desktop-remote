#!/usr/bin/env node
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { randomBytes } from 'node:crypto';
import { createGateway } from './gateway.mjs';
import { connectInteractive, inspectWorkspace, resolveDesktopCommander } from './device.mjs';
const [command='help',...args]=process.argv.slice(2);
const option=(name,fallback)=>args.includes(name)?args[args.indexOf(name)+1]:fallback;
const state=path.resolve(option('--state',process.env.FLINT_LOCAL_STATE||path.join(os.homedir(),'.flint-remote')));
const configPath=path.join(state,'gateway.json');
const secret=()=>randomBytes(32).toString('hex');
async function load(){
  const c=JSON.parse(await fs.readFile(configPath,'utf8'));
  if(!c.adminToken||!c.controllerToken||!Number.isInteger(c.port))throw Error('invalid gateway configuration');
  return c;
}
async function admin(c,route,body={}){
  const response=await fetch('http://127.0.0.1:'+c.port+route,{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+c.adminToken},body:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(10000)});
  const data=await response.json();
  if(!response.ok)throw Error(data.error||'request failed');
  return data;
}
async function main(){
  if(command==='help'||command==='--help'){
    console.log(`Flint Remote · 0.2.0 · read-only workspace preview
Usage:
  flint-remote status [--account HTTPS_URL]
  flint-remote doctor [--workspace DIRECTORY] [--executor ENTRY]
  flint-remote init [--state DIR] [--port PORT]
  flint-remote gateway [--state DIR]
  flint-remote enroll [--state DIR]
  flint-remote connect --relay URL --workspace DIRECTORY
  flint-remote devices [--state DIR]
  flint-remote revoke --device ID [--state DIR]
  flint-remote endpoint [--state DIR]
The gateway listens on loopback only. Device enrollment is explicit,
session-bound and read-only. No remote shell or file-write interface.`);
    return;
  }
  if(command==='connect')return connectInteractive(args);
  if(command==='status'){const {main}=await import('./status-client.mjs');return main(args);}
  if(command==='doctor'){
    const [major,minor]=process.versions.node.split('.').map(Number);
    const runtimeOK=major>22||(major===22&&minor>=12);
    let engineOK=false,workspaceOK=true;
    console.log('Node.js '+process.versions.node+' — '+(runtimeOK?'supported':'requires 22.12+'));
    try{
      const entry=option('--executor')||resolveDesktopCommander();
      const stat=await fs.stat(entry);
      if(!stat.isFile())throw Error('not a file');
      engineOK=true;
    }catch{}
    console.log('Desktop Commander local engine — '+(engineOK?'found':'not found; see README'));
    if(option('--workspace')){
      try{await inspectWorkspace(option('--workspace'));}catch{workspaceOK=false;}
      console.log('Selected workspace — '+(workspaceOK?'directory exists':'invalid directory'));
    }
    process.exitCode=runtimeOK&&engineOK&&workspaceOK?0:1;
    return;
  }
  if(command==='init'){
    const port=Number(option('--port','8787'));
    if(!Number.isInteger(port)||port<1024||port>65535)throw Error('invalid port');
    await fs.mkdir(state,{recursive:true,mode:0o700});
    await fs.writeFile(configPath,JSON.stringify({port,adminToken:secret(),controllerToken:secret()},null,2)+'\n',{flag:'wx',mode:0o600});
    console.log('Configuration created. Keep it private.');return;
  }
  const c=await load();
  if(command==='gateway'){
    const server=createGateway({...c,audit:x=>console.log(JSON.stringify(x))});
    server.listen(c.port,'127.0.0.1',()=>{console.log('Flint Remote dashboard: http://127.0.0.1:'+c.port+'/');console.log('MCP endpoint: http://127.0.0.1:'+c.port+'/mcp');});
    const close=()=>server.close();
    process.once('SIGINT',close);process.once('SIGTERM',close);
    return;
  }
  if(command==='enroll'){
    const data=await admin(c,'/v1/enrollment');
    console.log('Single-use enrollment code (valid 5 minutes; share only with device owner): '+data.code);return;
  }
  if(command==='devices'){console.log(JSON.stringify(await admin(c,'/v1/devices'),null,2));return;}
  if(command==='revoke'){if(!option('--device'))throw Error('--device ID required');console.log(JSON.stringify(await admin(c,'/v1/revoke',{deviceId:option('--device')})));return;}
  if(command==='endpoint'){console.log('MCP URL: http://127.0.0.1:'+c.port+'/mcp\nController token is stored in the private gateway.json file. Do not share the admin token.');return;}
  throw Error('unknown command; see flint-remote help');
}
main().catch(e=>{console.error('Flint Remote: '+e.message);process.exitCode=1;});
