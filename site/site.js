'use strict';
for(const button of document.querySelectorAll('[data-copy]')){
  button.addEventListener('click',async()=>{
    const source=document.getElementById(button.dataset.copy);
    if(!source)return;
    try{await navigator.clipboard.writeText(source.textContent);button.textContent='已复制';}
    catch{button.textContent='请手动复制';}
    setTimeout(()=>{button.textContent='复制';},1800);
  });
}
