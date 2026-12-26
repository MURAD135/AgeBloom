// Civil-day arithmetic. Reject unsupported calendars and invalid round trips.
const utcDay=n=>new Date(n*day);
const localDay=n=>{const t=utcDay(n);return new Date(t.getUTCFullYear(),t.getUTCMonth(),t.getUTCDate(),12)};
const umm=(()=>{try{
 const f=new Intl.DateTimeFormat('en',{calendar:'islamic-umalqura',timeZone:'UTC',numberingSystem:'latn',year:'numeric',month:'numeric',day:'numeric'});
 return f.resolvedOptions().calendar==='islamic-umalqura'?f:null;
}catch{return null}})();
function lunarParts(n){
 if(!umm)throw Error('calendar');
 const p=Object.fromEntries(umm.formatToParts(utcDay(n)).map(x=>[x.type,Number(x.value)]));
 if(!p.year||!p.month||!p.day)throw Error('parts');
 return [p.year,p.month,p.day];
}
const monthStarts=new Map();
function lunarStart(k){
 if(!Number.isInteger(k)||k<1356*12||k>1501*12)throw Error('bounds');
 if(monthStarts.has(k))return monthStarts.get(k);
 let a=Date.UTC(1936,0,1)/day,b=Date.UTC(2078,0,1)/day;
 while(a<b){
  const n=Math.floor((a+b)/2),[y,m]=lunarParts(n);
  if(y*12+m-1<k)a=n+1;else b=n;
 }
 const [yy,mm,dd]=lunarParts(a);
 if(yy*12+mm-1!==k||dd!==1)throw Error('unavailable');
 monthStarts.set(k,a);return a;
}
function fromLunar(y,m,d){
 if(![y,m,d].every(Number.isInteger)||y<1356||y>1500||m<1||m>12||d<1||d>30)throw Error('date');
 const n=lunarStart(y*12+m-1)+d-1;
 if(lunarParts(n).join('/')!==[y,m,d].join('/')||serial(localDay(n))!==n)throw Error('round trip');
 return localDay(n);
}
function lunarPeriod(a,z){
 const [y,m,d]=lunarParts(serial(a)),[ey,em,ed]=lunarParts(serial(z));
 if(serial(fromLunar(y,m,d))!==serial(a)||serial(fromLunar(ey,em,ed))!==serial(z))throw Error('mismatch');
 const start=y*12+m-1;
 const anchor=k=>Math.min(lunarStart(start+k)+d-1,lunarStart(start+k+1)-1);
 let delta=(ey-y)*12+em-m;
 if(anchor(delta)>serial(z))delta--;
 return [Math.floor(delta/12),delta%12,serial(z)-anchor(delta)];
}
function previewLunar(editingYear=false){
 $('useHijri').disabled=true;
 const fields=['hYear','hMonth','hDay'].map(id=>latin($(id).value.trim()));
 // Keep the live region quiet while the date is incomplete. Invalidate
 // the previous preview immediately, including when a digit is erased.
 if(!fields.every(Boolean)||(editingYear&&/^\d{1,3}$/.test(fields[0]))){
  set('converted','');return null
 }
 try{
  if(!fields.every(s=>/^\d+$/.test(s)))throw Error('input');
  const date=fromLunar(...fields.map(Number));
  if(!civil(iso(date))){set('converted',copy.futureBirth);return null}
  set('converted',fmt(date)+' · '+translated(date,'islamic-umalqura'));
  $('useHijri').disabled=false;
  return iso(date);
 } catch{set('converted',umm?copy.lunarInvalid:copy.unavailable);return null}
}
$('lunarDialog').oninput=event=>previewLunar(event.target===$('hYear'));
$('hYear').onblur=()=>{
 if($('lunarDialog').open&&/^\d{1,3}$/.test(latin($('hYear').value.trim())))previewLunar()
};
function clearLunarEntry(){
 for(const id of ['hYear','hMonth','hDay'])$(id).value='';
 set('converted','')
}
$('hijriOpen').onclick=()=>{
 clearLunarEntry();
 $('lunarFor').hidden=!comparing;
 $('destination').value=comparing&&$('birth').value&&!$('other').value?'other':'birth';
 $('lunarDialog').showModal();previewLunar();$('hDay').focus()
};
afterClose('lunarDialog',clearLunarEntry);
$('useHijri').onclick=()=>{
 const value=previewLunar();if(!value)return;
 if($('destination').value==='birth')linkedBirth=null;
 $($('destination').value).value=value;$('lunarDialog').close();confirmEnteredDate()
};
