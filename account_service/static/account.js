'use strict';
const tabs=[...document.querySelectorAll('[data-platform-tab]')];
for(const tab of tabs)tab.addEventListener('click',()=>{
  for(const t of tabs){const selected=t===tab;t.classList.toggle('selected',selected);t.setAttribute('aria-pressed',String(selected));}
  for(const panel of document.querySelectorAll('[data-platform-panel]'))panel.hidden=panel.dataset.platformPanel!==tab.dataset.platformTab;
});
for(const button of document.querySelectorAll('[data-copy]'))button.addEventListener('click',async()=>{
  const source=document.getElementById(button.dataset.copy);
  if(!source)return;
  try{await navigator.clipboard.writeText(source.textContent);button.textContent='已复制';}
  catch{const selection=window.getSelection();const range=document.createRange();range.selectNodeContents(source);selection.removeAllRanges();selection.addRange(range);button.textContent='请手动复制';}
  setTimeout(()=>button.textContent='复制',1800);
});
