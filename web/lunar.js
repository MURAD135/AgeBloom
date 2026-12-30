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
 if(!Number.isInteger(p.year)||!Number.isInteger(p.month)||!Number.isInteger(p.day)||
    p.year<1||p.month<1||p.month>12||p.day<1||p.day>30)throw Error('parts');
 return [p.year,p.month,p.day];
}
const monthStarts=new Map();
function lunarStart(k,near){
 if(!Number.isInteger(k)||k<1356*12||k>1501*12)throw Error('bounds');
 if(monthStarts.has(k))return monthStarts.get(k);
 // When converting a known civil day we already have a point inside the
 // requested month. Confirm its first day with the calendar itself. A
 // missing or inconsistent hint still takes the full inverse search.
 if(Number.isInteger(near)){
  const [y,m,d]=lunarParts(near);
  if(y*12+m-1===k&&d>=1&&d<=30){
   const first=near-d+1;
   const [fy,fm,fd]=lunarParts(first);
   if(fy===y&&fm===m&&fd===1){monthStarts.set(k,first);return first}
  }
 }
 let a=Date.UTC(1936,0,1)/day,b=Date.UTC(2078,0,1)/day;
 while(a<b){
  const n=Math.floor((a+b)/2),[y,m]=lunarParts(n);
  if(y*12+m-1<k)a=n+1;else b=n;
 }
 const [yy,mm,dd]=lunarParts(a);
 if(yy*12+mm-1!==k||dd!==1)throw Error('unavailable');
 monthStarts.set(k,a);return a;
}
function fromLunar(y,m,d,near){
 if(![y,m,d].every(Number.isInteger)||y<1356||y>1500||m<1||m>12||d<1||d>30)throw Error('date');
 const n=lunarStart(y*12+m-1,near)+d-1;
 if(lunarParts(n).join('/')!==[y,m,d].join('/')||serial(localDay(n))!==n)throw Error('round trip');
 return localDay(n);
}
// Alongside the reviewed 1356–1411 table, two published dates in
// Dhu al-Hijjah 1419 differ from some engines (see the changelog).
// Cover the union of the printed and device months at either boundary.
// This only qualifies the display. Keep conversion and stored dates intact.
const printedMonth={year:1419,month:12,first:Date.UTC(1999,2,18)/day,last:Date.UTC(1999,3,16)/day};
function reviewedLunarMonth(y,m){
 return (y>=1356&&y<=1411)||(y===printedMonth.year&&m===printedMonth.month)
}
function lunarQualifier(y,m,n){
 const printed=n>=printedMonth.first&&n<=printedMonth.last;
 return printed||reviewedLunarMonth(y,m)?copy.estimate+' · ':''
}
function lunarPeriod(a,z,initial=null){
 const first=serial(a),last=serial(z);
 const [y,m,d]=initial||lunarParts(first),[ey,em,ed]=lunarParts(last);
 if(serial(fromLunar(y,m,d,first))!==first||serial(fromLunar(ey,em,ed,last))!==last)throw Error('mismatch');
 const current=ey*12+em-1,start=lunarStart(current);
 // Thirty days past day one lies inside the following 29/30-day month.
 // Use that only as a search hint. Keep clamping at the actual boundary.
 const next=lunarStart(current+1,start+30);
 let delta=(ey-y)*12+em-m;
 let anchor=Math.min(start+d-1,next-1);
 if(anchor>last){
  delta--;
  anchor=Math.min(lunarStart(current-1,start-1)+d-1,start-1)
 }
 return [Math.floor(delta/12),delta%12,last-anchor];
}
// Only describe a short month when this device can prove its last
// day and both ends of its range. Never substitute a Gregorian date.
function historicalMonthMessage(fields){
 const [year,month,day]=fields;
 if(!umm||day!=='30'||!/^\d{4}$/.test(year)||!/^\d{1,2}$/.test(month))return '';
 const y=Number(year),m=Number(month);
 if(m<1||m>12||!reviewedLunarMonth(y,m))return '';
 try{
  const key=y*12+m-1,first=lunarStart(key),next=lunarStart(key+1);
  if(next-first!==29)return '';
  const matches=(date,monthKey,d)=>{
   const [yr,mo,n]=lunarParts(date);
   return yr*12+mo-1===monthKey&&n===d
  };
  return matches(first,key,1)&&matches(next-1,key,29)&&matches(next,key+1,1)?copy.shortLunarMonth:''
 }catch{return ''}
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
 } catch{set('converted',historicalMonthMessage(fields)||(umm?copy.lunarInvalid:copy.unavailable));return null}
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
