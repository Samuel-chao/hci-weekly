'use strict';
const $=s=>document.querySelector(s);
const all=s=>[...document.querySelectorAll(s)];
const icon=id=>'<svg aria-hidden="true"><use href="#i-'+id+'"/></svg>';
const total=p=>p.scores.reduce((a,b)=>a+b);
const shelfKey='hci-weekly.saved.v1';
let saved;
try{saved=new Set(JSON.parse(localStorage.getItem(shelfKey)||'[]'))}catch{saved=new Set()}
const dialog=$('#detail'), body=$('#dialog-body'), grid=$('#papers');
const collection=()=>library.filter(p=>saved.has(p.doi));
const date=p=>p.date.slice(5).replace('-','.').replace(/^0/,'');
const rank=p=>`<span class="score" aria-label="总分 ${total(p)}，满分 15"><b>${total(p)}</b><span> / 15</span></span>`;
const bookmark=p=>`<button class="mark" data-save="${p.doi}" aria-label="收藏《${p.name||p.title}》" title="${saved.has(p.doi)?'取消收藏':'收藏论文'}" aria-pressed="${saved.has(p.doi)}">${icon('book')}</button>`;
const journal=p=>`<span class="journal ${p.j}">${p.j}</span>`;
const source=p=>`<a href="https://doi.org/${p.doi}" class="doi" rel="noopener noreferrer" target="_blank">${icon('link')}${p.doi}</a>`;
let timer;
function announce(txt){
 const t=$('#toast');t.textContent=txt;t.classList.add('show');
 clearTimeout(timer);timer=setTimeout(()=>t.classList.remove('show'),2200)
}
function updateShelf(){
 const n=saved.size,ct=$('#savedcount');
 ct.hidden=n===0;ct.textContent=n;
 $('#shelf').setAttribute('aria-label','我的收藏，'+n+' 篇');
 all('.mark').forEach(b=>{
  const present=saved.has(b.dataset.save);
  b.setAttribute('aria-pressed',present);b.title=present?'取消收藏':'收藏论文';
 })
}
function toggleSaved(doi){
 if(saved.has(doi))saved.delete(doi);else saved.add(doi);
 let txt=saved.has(doi)?'已加入我的收藏':'已取消收藏';
 try{localStorage.setItem(shelfKey,JSON.stringify([...saved]))}catch{txt+='（仅本次浏览有效）'}
 updateShelf();
 if(dialog.open&&dialog.dataset.kind==='shelf'){
   const i=all('#dialog-body .mark').findIndex(b=>b.dataset.save===doi);
   openShelf();const btns=all('#dialog-body .mark');(btns[Math.min(i,btns.length-1)]||$('#close')).focus();
 }else if(dialog.open){$('#dialog-kind').textContent=txt}else announce(txt);
}
function render(){
 const filter=$('#journal').value, sort=$('#sort').value;
 const subset=papers.filter(p=>filter==='all'||p.j===filter);
 if(sort==='date')subset.sort((a,b)=>b.date.localeCompare(a.date));
 else if(sort==='fit')subset.sort((a,b)=>b.scores[2]-a.scores[2]||total(b)-total(a));
 else subset.sort((a,b)=>total(b)-total(a));
 $('#paper-count').textContent=subset.length;
 grid.innerHTML=subset.map(p=>`
 <article class="paper" id="paper-${p.doi}">
 <div class="art"><img src="./${p.art}.svg" alt="" width="800" height="380"></div>
 <div class="info">
 <div class="meta">${journal(p)}<span class="when"><time datetime="${p.date}">${p.origin?p.date:date(p)+" 发布"}</time></span>${rank(p)}</div>
 <h3><button class="opener" data-open="${p.art}" aria-haspopup="dialog">${p.name}</button></h3>
 <p class="english" lang="en">${p.title}</p>
 <div class="paperbottom"><span>${p.origin?'<small style="display:block;color:#2257a7">'+p.origin+' · '+p.tag+'</small>':''}${p.blurb}</span></div>
 </div>${bookmark(p)}</article>`).join('');
}
function watchRow(p){
 return `<article class="watchrow" id="paper-${p.doi}">${journal(p)}<div><h3 lang="en"><a href="https://doi.org/${p.doi}" target="_blank" rel="noopener noreferrer">${p.title}</a></h3>
 <p>${p.note}</p>${source(p)}${p.scores?'<p class="smallnote">'+p.date+' · 新颖性 '+p.scores[0]+' / 5 · 可转化性 '+p.scores[1]+' / 5 · 合计 '+total(p)+' / 10</p>':p.tag?'<span class="smallnote"> · '+p.date+'</span>':''}</div>${bookmark(p)}</article>`;
}
function showDialog(kind,label,html){
 dialog.dataset.kind=kind;$('#dialog-kind').textContent=label;body.innerHTML=html;
 if(!dialog.open)dialog.showModal();
 dialog.scrollTop=0;$('#close').focus({preventScroll:true});
}
function showPaper(id){
 const p=library.find(x=>x.art===id);
 const fromShelf=dialog.open&&dialog.dataset.kind==='shelf';
 showDialog('paper',p.origin?p.origin+' · '+p.tag:'精选论文',`<div class="paperheader">
 <div class="meta">${journal(p)}<span class="when">${p.date}</span>${bookmark(p)}</div>
 <h2 id="dialog-title">${p.name}</h2><p class="fullname" lang="en">${p.title}</p>
 ${source(p)}</div>
 <div class="points">${rank(p)}${['新颖性','可转化性','契合度'].map((label,i)=>'<span>'+label+' <b>'+p.scores[i]+'</b></span>').join('')}</div>
 <div class="prose"><h3>核心发现</h3><p>${p.find}</p>
 ${p.origin?'<h3>可借用的实验部件</h3><p>'+p.parts+'</p><h3>证据强度</h3><p>'+p.evidence+'</p><h3>改变的实验决策</h3><p>'+p.decision+'</p>':'<h3>与 HCI 的关联</h3><p>'+p.link+'</p>'}
 <div class="proposal"><h3>研究问题与实验构想</h3>
 <p class="rq" lang="en">${p.rq}</p><p>${p.plan}</p>${p.gear?'<p style="margin-top:10px"><b>设备可行性　</b>'+p.gear+'</p>':''}
 </div>${p.extra?'<div style="margin-top:20px">'+p.extra+'</div>':''}</div>
 <div class="endlinks"><a class="action" href="https://pubmed.ncbi.nlm.nih.gov/${p.pmid}/" target="_blank" rel="noopener noreferrer">PubMed 摘要</a>
 <a class="action download" target="_blank" rel="noopener noreferrer" href="https://doi.org/${p.doi}">查看原文</a></div>
 ${fromShelf?'<button id="back" class="back">返回我的收藏</button>':''}`);
 if(fromShelf)$('#back').onclick=openShelf;
}
function openShelf(){
 const entries=collection();
 showDialog('shelf','HCI Weekly',`<h2 id="dialog-title">我的收藏 <span class="count">${entries.length}</span></h2><p class="smallnote">收藏保存在当前浏览器中。</p>`+
 (entries.length?entries.map(p=>p.art?`<article class="savedrow"><img src="./${p.art}.svg" width="96" height="66" alt=""><div>${journal(p)}<h3><button data-open="${p.art}">${p.name}</button></h3></div>${bookmark(p)}</article>`:watchRow(p)).join(''):`<div class="empty">${icon('book')}<h3>还没有收藏</h3><p>点按论文旁的书签，留到下次阅读。</p></div>`));
}
document.addEventListener('click',e=>{
 const save=e.target.closest('[data-save]'),open=e.target.closest('[data-open]');
 if(save)toggleSaved(save.dataset.save);
 if(open)showPaper(open.dataset.open);
 if(!e.target.closest('#menu'))setMenu(false);
});
$('#journal').onchange=$('#sort').onchange=render;
all('[data-mode]').forEach(b=>b.onclick=()=>{
 grid.classList.toggle('list',b.dataset.mode==='list');
 all('[data-mode]').forEach(x=>x.setAttribute('aria-pressed',b===x))
});
$('#shelf').onclick=()=>location.assign('./library.html?saved=1');
$('#close').onclick=()=>dialog.close();
dialog.addEventListener('click',e=>{
 if(e.target!==dialog)return;
 const r=dialog.getBoundingClientRect();
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()
});
function setMenu(open){$('#mainnav').classList.toggle('expanded',open);$('#menu').setAttribute('aria-expanded',open)}
$('#menu').onclick=()=>setMenu(!$('#mainnav').matches('.expanded'));
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#mainnav').matches('.expanded')){setMenu(false);$('#menu').focus()}});
const links=all('#mainnav a');
let frame=0;
function highlight(){
 frame=0;
 const isBottom=window.innerHeight+window.scrollY>=document.documentElement.scrollHeight-3;
 let current=isBottom?links.at(-1):links.filter(a=>$(a.hash).getBoundingClientRect().top<105).at(-1)||links[0];
 links.forEach(a=>{if(current===a)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')})
}
window.addEventListener('scroll',()=>{if(!frame)frame=requestAnimationFrame(highlight)},{passive:true});
window.addEventListener('resize',highlight);
window.addEventListener('storage',e=>{if(e.key===shelfKey){try{saved=new Set(JSON.parse(e.newValue||'[]'));updateShelf();if(dialog.open&&dialog.dataset.kind==='shelf')openShelf()}catch{}}});
window.addEventListener('pageshow',e=>{
 if(e.persisted){try{saved=new Set(JSON.parse(localStorage.getItem(shelfKey)||'[]'))}catch{}updateShelf()}
});
if($('#extras'))$('#extras').innerHTML=focusEdition.extras.map(watchRow).join('');
$('#watchlist').innerHTML=watch.map(watchRow).join('');
render();updateShelf();highlight();

// Links from the cross-issue library identify papers by DOI in both trial editions.
function visitTrialPaper(){
 const key=location.hash.slice(1);
 if(!key.startsWith('paper-'))return;
 const p=papers.find(x=>'paper-'+x.doi===key);
 if(p&&!document.getElementById(key)){$('#journal').value='all';render()}
 const row=document.getElementById(key);
 if(!row)return;
 row.scrollIntoView({block:'center'});
 if(p)showPaper(p.art);
 else row.querySelector('a').focus({preventScroll:true});
}
window.addEventListener('hashchange',visitTrialPaper);
visitTrialPaper();

$('#share').addEventListener('click',async()=>{
 const link=$('link[rel="canonical"]').href;
 try{
  await navigator.clipboard.writeText(link);
  announce('已复制周报链接');
 }catch{
  window.prompt('复制周报链接',link);
 }
});
