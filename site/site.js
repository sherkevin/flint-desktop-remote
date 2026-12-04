'use strict';
const tabs=[...document.querySelectorAll('[data-platform-tab]')];
function choosePlatform(value){
  for(const tab of tabs){const selected=tab.dataset.platformTab===value;tab.classList.toggle('selected',selected);tab.setAttribute('aria-pressed',String(selected));}
  for(const panel of document.querySelectorAll('[data-platform-panel]'))panel.hidden=panel.dataset.platformPanel!==value;
}
for(const tab of tabs)tab.addEventListener('click',()=>choosePlatform(tab.dataset.platformTab));
if(tabs.length){
 const p=(navigator.userAgentData?.platform||navigator.platform||'').toLowerCase();
 if(p.includes('mac'))choosePlatform('macos');else if(p.includes('linux')&&!p.includes('android'))choosePlatform('linux');else choosePlatform('windows');
}
for(const button of document.querySelectorAll('[data-copy]')){
  button.addEventListener('click',async()=>{
    const source=document.getElementById(button.dataset.copy);
    if(!source)return;
    try{await navigator.clipboard.writeText(source.textContent);button.textContent='已复制';}
    catch{const selection=window.getSelection();const range=document.createRange();range.selectNodeContents(source);selection.removeAllRanges();selection.addRange(range);button.textContent='请手动复制';}
    setTimeout(()=>{button.textContent='复制';},1800);
  });
}
