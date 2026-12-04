'use strict';
const $=id=>document.getElementById(id);
let adminToken='',generation=0,busy=false,codeTimer;
const setStatus=value=>{$('status').textContent=value;};
function clearCode(){
  clearTimeout(codeTimer);codeTimer=undefined;
  $('code').textContent='';$('expiry').textContent='';$('code-box').hidden=true;
}
function clearSession(){
  generation++;adminToken='';$('token').value='';clearCode();$('devices').replaceChildren();
  $('pair-panel').hidden=true;$('devices-panel').hidden=true;$('logout').hidden=true;
  setStatus('Not connected.');
}
async function api(route,body={}){
  const current=generation;
  const response=await fetch(route,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+adminToken},body:JSON.stringify(body),redirect:'error',cache:'no-store'});
  if(current!==generation)throw Error('Session changed.');
  if(response.status===401){clearSession();throw Error('Authorization rejected.');}
  if(!response.ok)throw Error('Request failed ('+response.status+').');
  return response.json();
}
function renderDevices(items){
  $('devices').replaceChildren();$('count').textContent=items.length+' enrolled';
  if(!items.length){const p=document.createElement('p');p.textContent='No paired devices yet.';$('devices').append(p);return;}
  for(const item of items){
    const row=document.createElement('div');row.className='device';
    const info=document.createElement('div');info.className='device-info';
    const name=document.createElement('strong');name.textContent=item.name;
    const id=document.createElement('small');id.textContent=item.id;
    info.append(name,id);
    const state=document.createElement('span');state.className='device-state';state.textContent=item.online?'Online':'Offline';
    const revoke=document.createElement('button');revoke.className='danger';revoke.textContent='Revoke';
    revoke.addEventListener('click',()=>perform(async()=>{
      if(!window.confirm('Revoke this device session?'))return;
      await api('/v1/revoke',{deviceId:item.id});await refresh();setStatus('Device revoked.');
    }));
    row.append(info,state,revoke);$('devices').append(row);
  }
}
async function refresh(){const result=await api('/v1/devices');renderDevices(result.devices);}
async function perform(fn){
  if(busy)return;busy=true;
  const initial=generation;
  try{await fn();}catch(error){if(initial===generation||!adminToken)setStatus(error.message);}
  finally{busy=false;}
}
$('auth').addEventListener('submit',event=>{
  event.preventDefault();const entered=$('token').value.trim();
  perform(async()=>{
    clearSession();adminToken=entered;
    try{
      await refresh();
      $('pair-panel').hidden=false;$('devices-panel').hidden=false;$('logout').hidden=false;
      setStatus('Connected to the local gateway.');
    }catch(error){clearSession();setStatus(error.message);}
  });
});
$('logout').addEventListener('click',clearSession);
$('refresh').addEventListener('click',()=>perform(refresh));
$('enroll').addEventListener('click',()=>perform(async()=>{
  clearCode();const result=await api('/v1/enrollment');
  $('code').textContent=result.code;$('expiry').textContent='Expires in '+result.expiresIn+' seconds.';
  $('code-box').hidden=false;
  codeTimer=setTimeout(clearCode,result.expiresIn*1000);
}));
window.addEventListener('pagehide',clearSession);
