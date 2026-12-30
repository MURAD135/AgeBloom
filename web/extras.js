for(const b of document.querySelectorAll('[data-close]'))b.onclick=()=>b.closest('dialog').close();
const tones={leaf:['#0c4037','#20745c','#d8faad'],iris:['#352144','#734088','#f6d4ff'],sea:['#092a45','#16718b','#b8edff']};
function toneButtons(type,selection){
 document.querySelectorAll('[data-'+type+']').forEach(b=>{
  const selected=String(b.dataset[type]===selection),label=copy.color+' '+b.textContent;
  if(b.getAttribute('aria-pressed')!==selected)b.setAttribute('aria-pressed',selected);
  if(b.getAttribute('aria-label')!==label)b.setAttribute('aria-label',label)
 })
}
function appearance(theme){
 if($('scheme').value!==theme)$('scheme').value=theme;
 const tone=prefs('tone','leaf');
 if(document.documentElement.dataset.tone!==tone)document.documentElement.dataset.tone=tone;
 toneButtons('palette',tone)
}
// The first translation runs before the palette is bound. Later language
// changes only need new accessible names, not another preferences read.
document.addEventListener('translated',()=>{
 const tone=document.documentElement.dataset.tone;
 if(tone)toneButtons('palette',tone)
});
$('paletteOpen').onclick=()=>$('palette').showModal();
$('scheme').onchange=()=>{remember('theme',$('scheme').value);applyTheme()};
for(const b of document.querySelectorAll('[data-palette]'))b.onclick=()=>{remember('tone',b.dataset.palette);applyTheme()};
function updateExtras(now){
 try{
  const n=serial(birth),initial=lunarParts(n);
  set('lunarAge',lunarQualifier(initial[0],initial[1],n)+phrase(lunarPeriod(birth,now,initial)))
 }catch{set('lunarAge',copy.unavailable+' · 1356–1500')}
 timeline(now)
}
function timeline(now=new Date()){
 if(!birth)return;
 const years=calendar(birth,now)[0],days=serial(now)-serial(birth);
 const points=[[birth,copy.birthday],[now,copy.today],[shift(birth,12*(years+1)),copy.next]];
 for(const y of [1,5,10,18,21,30,40,50,60,70,80,90,100]){
  if(y<=years+10)points.push([shift(birth,12*y),quantity(y,'year')]);
 }
 const v=latin($('goal').value);
 if(/^\d{1,3}$/.test(v)&&Number(v)<=150)points.push([shift(birth,12*Number(v)),'★ '+quantity(+v,'year')]);
 for(const d of [Math.floor(days/1000)*1000,(Math.floor(days/1000)+1)*1000])if(d>0)points.push([localDay(serial(birth)+d),quantity(d,'day')]);
 const merged=new Map();
 for(const [date,label] of points.sort((a,b)=>serial(a[0])-serial(b[0]))){
  const key=iso(date);
  merged.set(key,[...(merged.get(key)||[]),label])
 }
 $('timeline').replaceChildren(...Array.from(merged,([key,labels])=>{
  const li=node('li'),btn=button([...new Set(labels)].join(' · '),()=>{
   $('target').value=key;compare();$('target').focus();$('target').scrollIntoView({block:'center'})
  });
  btn.append(node('small',fmt(new Date(key+'T12:00'))));li.append(btn);return li
 }));
}
$('goal').addEventListener('input',()=>timeline());
for(const b of document.querySelectorAll('[data-years]'))b.addEventListener('click',()=>timeline());
$('goTimeline').onclick=()=>{$('storyTitle').focus();$('history').scrollIntoView()};
function resetExtras(){
 set('lunarAge','');$('timeline').replaceChildren();clearArt()
}
let cardTone='leaf',artVersion=0;
const canvas=$('art');
function clearArt(){
 artVersion++;
 invalidateDocument('cardBox');
 // Discard the private bitmap on close. Ordinary age calculations and
 // resets must never instantiate the optional card rendering context.
 if(canvas.width||canvas.height){canvas.width=0;canvas.height=0}
 $('cardName').value='';
 $('withName').checked=$('withDate').checked=false;$('cardLabel').hidden=true;set('cardStatus','')
}
function drawCard(){
 if(!birth)return;
 artVersion++;
 invalidateDocument('cardBox');set('cardStatus','');
 if(!canvas.width){canvas.width=1080;canvas.height=1080}
 const ctx=canvas.getContext('2d');
 const unavailable=!ctx||!!ctx.isContextLost?.();
 $('download').disabled=$('share').disabled=unavailable;
 if(unavailable){set('cardStatus',copy.failed);return}
 toneButtons('card',cardTone);
 const [a,b,c]=tones[cardTone];
 const paint=ctx.createLinearGradient(0,1080,1080,0);
 paint.addColorStop(0,a);paint.addColorStop(1,b);
 ctx.fillStyle=paint;ctx.fillRect(0,0,1080,1080);
 ctx.save();ctx.translate(540,230);
 for(let i=0;i<12;i++){
  ctx.rotate(Math.PI/6);ctx.beginPath();ctx.ellipse(0,-84,32,72,0,0,2*Math.PI);ctx.lineWidth=4;ctx.strokeStyle=c;ctx.stroke()
 }
 ctx.restore();
 ctx.direction=document.dir;ctx.textAlign='center';
 function line(str,size,y,color){
  ctx.fillStyle=color;ctx.font='bold '+size+'px system-ui';ctx.fillText(str,540,y,960)
 }
 $('cardLabel').hidden=!$('withName').checked;
 line($('withName').checked&&$('cardName').value.trim()||copy.mine,52,490,c);
 line(phrase(calendar(birth,new Date())),76,635,'white');
 if($('withDate').checked)line(fmt(birth),42,762,c);
 line('AgeBloom',52,982,'white');
}
$('makeCard').onclick=()=>{clearArt();cardTone=prefs('tone','leaf');$('cardBox').showModal();drawCard()};
afterClose('cardBox',clearArt);
$('cardBox').oninput=drawCard;
for(const b of document.querySelectorAll('[data-card]'))b.onclick=()=>{cardTone=b.dataset.card;drawCard()};
function saveBlob(blob,name){
 const url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000)
}
function currentArt(action){
 if(!canvas.width||!canvas.height||$(action).disabled)return;
 const version=artVersion;
 const current=()=>version===artVersion&&$('cardBox').open&&birth&&birth<=new Date();
 if(!current())return;
 function failed(e){if(current()&&e?.name!=='AbortError')set('cardStatus',copy.failed)}
 try{
  if(nativePort){
   const image=canvas.toDataURL().split(',')[1];
   if(action==='share')postNative('share',image);else requestDocument('image',image);
   return
  }
  canvas.toBlob(async blob=>{
   if(!current())return;
   if(!blob){failed();return}
   try{
    if(action==='share')await navigator.share({files:[new File([blob],'AgeBloom.png',{type:'image/png'})]});
    else saveBlob(blob,'AgeBloom.png')
   }catch(e){failed(e)}
  })
 }catch(e){failed(e)}
}
$('download').onclick=()=>currentArt('download');
$('share').hidden=!navigator.share||!navigator.canShare?.({files:[new File([''],'AgeBloom.png',{type:'image/png'})]});
$('share').onclick=()=>currentArt('share');
