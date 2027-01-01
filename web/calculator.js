
const $=id=>document.getElementById(id), day=86400000;
let lang='ar',locale='ar-IQ',L=null,copy;
const pad=n=>String(n).padStart(2,'0');
const iso=d=>[String(d.getFullYear()).padStart(4,'0'),pad(d.getMonth()+1),pad(d.getDate())].join('-');
const serial=d=>{const u=new Date(0);u.setUTCFullYear(d.getFullYear(),d.getMonth(),d.getDate());return +u/day};
function sorani(d,system,parts){
 const months={
 gregory:'کانوونی دووەم|شوبات|ئازار|نیسان|ئایار|حوزەیران|تەممووز|ئاب|ئەیلوول|تشرینی یەکەم|تشرینی دووەم|کانوونی یەکەم',
 'islamic-umalqura':'موحەڕەم|سەفەر|ڕەبیعی یەکەم|ڕەبیعی دووەم|جومادای یەکەم|جومادای دووەم|ڕەجەب|شەعبان|ڕەمەزان|شەوال|زولقەعدە|زولحیججە',
 persian:'خاکەلێوە|گوڵان|جۆزەردان|پووشپەڕ|گەلاوێژ|خەرمانان|ڕەزبەر|گەڵاڕێزان|سەرماوەز|بەفرانبار|ڕێبەندان|ڕەشەمە'}
 const v=parts||Object.fromEntries(dateFormatter(system,'en',true).formatToParts(d).map(x=>[x.type,x.value]));
 return v.day+'ی '+months[system].split('|')[Number(v.month)-1]+'ی '+v.year;
}
const dayFormats=new Map();
const soraniWeekdays='یەکشەممە دووشەممە سێشەممە چوارشەممە پێنجشەممە هەینی شەممە'.split(' ');
function fmt(d){
 if(lang==='ckb')return soraniWeekdays[d.getDay()]+'، '+sorani(d,'gregory');
 const key=locale+'|'+activeZone;
 if(!dayFormats.has(key))dayFormats.set(key,new Intl.DateTimeFormat(locale+'-u-ca-gregory-nu-latn',{weekday:'long',day:'numeric',month:'long',year:'numeric'}));
 return dayFormats.get(key).format(d)
}
function systemZone(){
 // Query the current zone rather than caching a formatter across resumes.
 // Equal UTC offsets can belong to zones with different historical rules.
 try{
  const id=globalThis.Temporal?.Now?.timeZoneId?.();
  if(typeof id==='string'&&id)return id
 }catch{}
 return Intl.DateTimeFormat().resolvedOptions().timeZone
}
let activeZone=systemZone();
const numberFormats=new Map();
function num(n){
 const key=lang==='ar'?'en-US':locale;
 if(!numberFormats.has(key))numberFormats.set(key,new Intl.NumberFormat(key));
 return numberFormats.get(key).format(n)
}
// UTC here represents date fields only. A zone can skip a whole calendar
// day, even the last of a month. Local midnight cannot give its length.
function civilAnchor(start,months){
 const end=new Date(0);
 end.setUTCFullYear(start.getUTCFullYear(),start.getUTCMonth()+months+1,0);
 end.setUTCDate(Math.min(end.getUTCDate(),start.getUTCDate()));
 return end
}
function civilPeriod(start,end){
 let months=(end.getUTCFullYear()-start.getUTCFullYear())*12+end.getUTCMonth()-start.getUTCMonth();
 let anchor=civilAnchor(start,months);
 if(anchor>end)anchor=civilAnchor(start,--months);
 return [Math.floor(months/12),months%12,(end-anchor)/day]
}
function shift(d,m){
 const date=civilAnchor(new Date(serial(d)*day),m);
 // An event must occur at an actual local time. A missing midnight rolls
 // forward by the local gap, matching the reminder's local-time policy.
 const out=new Date(2000,0,1);
 out.setFullYear(date.getUTCFullYear(),date.getUTCMonth(),date.getUTCDate());
 return out
}
function calendar(b,t){return civilPeriod(new Date(serial(b)*day),new Date(serial(t)*day))}
function phrase(a){
 if(L)return a.map((n,i)=>quantity(n,['year','month','day'][i])).join(' · ');
 return a.map((n,i)=>{
 const words=[['سنة','سنتان','سنوات'],['شهر','شهران','أشهر'],['يوم','يومان','أيام']][i];
 return !n?'':n===1?words[0]:n===2?words[1]:n+' '+words[n%100>=3&&n%100<=10?2:0]+(i===2&&(n%100<3||n%100>10)?'ًا':'');
 }).filter(Boolean).join(' و')||'يوم الميلاد';
}


const cells=['شهر تقويمي مكتمل','أسبوع مكتمل','يوم كامل','ساعة','دقيقة','ثانية'].map(label=>{
 const tile=document.createElement('div'),v=document.createElement('b'),s=document.createElement('span');
 tile.className='tile';s.textContent=label;v.dir='ltr';v.style.textAlign='right';tile.append(v,s);$('grid').append(tile);return v;
});
let which='today';
const systems=[['gregory','الميلادي'],['islamic-umalqura','الهجري القمري'],['chinese','الصيني التقليدي'],['persian','الهجري الشمسي']];
const animals='الفأر الثور النمر الأرنب التنين الأفعى الحصان الماعز القرد الديك الكلب الخنزير'.split(' ');
// Some Android ICU builds supply Gregorian month or era labels for Hijri
// numbers. Use numeric calendar parts and explicit, calendar-specific labels.
const calendarNames={
 'islamic-umalqura':{
  ar:'محرم|صفر|ربيع الأول|ربيع الآخر|جمادى الأولى|جمادى الآخرة|رجب|شعبان|رمضان|شوال|ذو القعدة|ذو الحجة',
  en:'Muharram|Safar|Rabi I|Rabi II|Jumada I|Jumada II|Rajab|Shaaban|Ramadan|Shawwal|Dhu al-Qadah|Dhu al-Hijjah',
  fr:'mouharram|safar|rabia al awal|rabia ath-thani|joumada al oula|joumada ath-thania|rajab|chaabane|ramadan|chawwal|dhou al qiʿda|dhou al hijja',
  tr:'Muharrem|Safer|Rebiülevvel|Rebiülahir|Cemaziyelevvel|Cemaziyelahir|Recep|Şaban|Ramazan|Şevval|Zilkade|Zilhicce'
 },
 persian:{
  ar:'فروردين|أرديبهشت|خرداد|تير|مرداد|شهريور|مهر|آبان|آذر|دي|بهمن|إسفند',
  en:'Farvardin|Ordibehesht|Khordad|Tir|Mordad|Shahrivar|Mehr|Aban|Azar|Dey|Bahman|Esfand'
 }
};
// Civil month boundaries checked against the Hong Kong Observatory's annual
// calendars where Android ICU and the independent comparison disagree.
// https://www.hko.gov.hk/en/gts/time/conversion.htm
// ISO start, length, related Gregorian year, lunar month (negative for leap).
const chineseWindows=[
 ['1917-03-23',29,1917,-2],['1917-04-21',30,1917,3],
 ['1922-06-25',29,1922,-5],['1922-07-24',30,1922,6],
 ['1954-02-03',30,1954,1],['1955-02-22',30,1955,2],
 ['1987-07-26',29,1987,-6],['1987-08-24',30,1987,7],
 ['1999-01-17',30,1998,12],['2012-08-17',30,2012,7],
 ['2018-11-08',29,2018,10],['2027-02-06',30,2027,1],
 ['2030-02-03',29,2030,1],
 // Civil calendar convention for the near-midnight lunation. Keep the
 // estimate visible and never substitute this date for a stored birthday.
 ['2057-09-28',30,2057,9],['2070-03-12',30,2070,2]
].map(([start,length,y,m])=>[Date.parse(start+'T00:00Z')/day,length,y,m]);
// HKO flags these future month starts as sensitive to small differences
// near local midnight. Mark the interval, including its uncertain start.
const uncertainMoons=[Date.UTC(2057,8,28),Date.UTC(2089,8,4),Date.UTC(2097,7,7)].map(ms=>ms/day);
function chineseParts(date,formatter){
 const n=serial(date);
 for(const [start,length,year,month] of chineseWindows){
  if(n>=start&&n<start+length)return [year,Math.abs(month),month<0,n-start+1];
  if(n===start-1&&(year===2018||year===2030))return year===2018?[2018,9,false,30]:[2029,12,false,30];
 }
 const parts=Object.fromEntries(formatter.formatToParts(date).map(p=>[p.type,p.value]));
 const year=Number(parts.relatedYear),m=/^(\d+)(bis)?$/.exec(parts.month),d=Number(parts.day);
 if(!m||!year||+m[1]<1||+m[1]>12||!Number.isInteger(d)||d<1||d>30)throw Error('calendar');
 return [year,Number(m[1]),!!m[2],d];
}
function dateFormatter(system,tag,numeric){
 const key=system+'|'+tag+'|'+numeric+'|'+activeZone;
 if(!dayFormats.has(key))dayFormats.set(key,new Intl.DateTimeFormat(tag,{calendar:system,numberingSystem:'latn',year:'numeric',month:numeric?'numeric':'long',day:'numeric'}));
 return dayFormats.get(key)
}
function translated(date,system){
 try{
 const chinese=system==='chinese';
 // Use the same civil-day and the same UTC Umm al-Qura formatter for
 // display, inverse conversion and age. Never derive it from local time twice.
 let parts=null,qualifier='';
 if(system==='islamic-umalqura'){
  const n=serial(date),[year,month,day]=lunarParts(n);
  if(year<1356||year>1500)throw Error();
  parts={year,month,day};
  qualifier=lunarQualifier(year,month,n);
  if(lang==='ckb')return qualifier+sorani(date,system,parts);
 }
 const f=parts?null:calendarNames[system]&&lang!=='ckb'?dateFormatter(system,'en',true):dateFormatter(system,chinese?'en-US':locale,chinese);
 if(f&&f.resolvedOptions().calendar!==system)throw Error();
 if(calendarNames[system]&&lang!=='ckb'){
  const p=parts||Object.fromEntries(f.formatToParts(date).map(part=>[part.type,part.value]));
  const names=calendarNames[system],month=(names[lang]||copy[system==='persian'?'solarNames':'lunarNames']||names.en).split('|')[Number(p.month)-1];
  if(!month||!Number(p.year)||!Number(p.day))throw Error();
  const suffix=system==='persian'?(lang==='ar'?'هـ.ش':'SH'):(lang==='ar'?'هـ':'AH');
  return qualifier+Number(p.day)+' '+month+' '+p.year+' '+suffix;
 }
 if(!chinese)return lang==='ckb'?sorani(date,system):f.format(date);
 const [y,m,leap,d]=chineseParts(date,f);
 const n=serial(date),prefix=uncertainMoons.some(start=>n>=start&&n<start+30)?copy.estimate+' · ':'';
 if(L)return prefix+L.day+' '+d+' · '+L.month+' '+m+(leap?' ('+L.leap+')':'')+' · '+L.animals.split(' ')[(y-4)%12]+' ('+y+')';
 return prefix+'يوم '+d+' من الشهر '+m+(leap?' الكبيس':'')+' · عام '+animals[(y-4)%12]+' ('+y+')';
 }catch{return L?L.unavailable:'غير متاح في هذا المتصفح'}
}
const wideCalendar=matchMedia('(min-width:760px)');
let monthChoice=null;
// Index by Sunday first, independent of the first day displayed in a locale.
// A single initial can stand for several days. Some WebViews also fall back
// to English for Sorani even when the app itself is in Sorani.
const weekdayCodes={
 ar:'ح ن ث ر خ ج س',ckb:'ی د س چ پ ه ش',en:'Su Mo Tu We Th Fr Sa',
 fr:'di lu ma me je ve sa',tr:'Pz Pt Sa Ça Pe Cu Ct',es:'do lu ma mi ju vi sá',
 de:'So Mo Di Mi Do Fr Sa',it:'do lu ma me gi ve sa',pt:'D 2ª 3ª 4ª 5ª 6ª S',
 nl:'zo ma di wo do vr za',pl:'ni po wt śr cz pt so',ro:'du lu ma mi jo vi sâ',
 el:'Κυ Δε Τρ Τε Πέ Πα Σά',sv:'sö må ti on to fr lö',uk:'нд пн вт ср чт пт сб',
 cs:'ne po út st čt pá so',ru:'вс пн вт ср чт пт сб'
};
let weekLayout=null;
function weekdayLabels(first){
 const codes=weekdayCodes[lang].split(' ');
 const names=lang==='ckb'?null:new Intl.DateTimeFormat(locale,{weekday:'long',timeZone:'UTC'});
 return Array.from({length:7},(_,i)=>{
  const day=(first+i)%7,cell=node('span',codes[day],'weekday');
  cell.title=names?names.format(new Date(Date.UTC(2023,0,1+day))):soraniWeekdays[day];
  return cell;
 });
}
// Preserve the text node as well as the surrounding live region. Replacing
// the children on every date selection creates discarded WebView nodes.
function calendarText(field,value){
 const text=field.firstChild;
 if(text?.nodeType===3&&!text.nextSibling){
  if(text.data!==value)text.data=value
 }else if(field.textContent!==value)field.textContent=value
}
function monthView(date,title){
 const key=lang+'|'+activeZone+'|'+iso(date);
 const grid=$('monthGrid');
 const panel=$('monthView'),opened=monthChoice??(!!birth||wideCalendar.matches);
 if(panel.open!==opened)panel.open=opened;
 if(grid.dataset.date===key)return;
 grid.dataset.date=key;
 calendarText($('monthTitle'),title??fmt(date));
 const year=date.getFullYear(),month=date.getMonth();
 const start=new Date(Date.UTC(year,month,1)),length=new Date(Date.UTC(year,month+1,0)).getUTCDate();
 // Reuse the seven names and the day cells. Do not retain a pool of
 // detached elements or a formatter for every month the user visits.
 if(weekLayout?.lang!==lang){
  let first=lang==='en'?0:['ar','ckb'].includes(lang)?6:1;
  try{const loc=new Intl.Locale(locale),info=loc.getWeekInfo?.()||loc.weekInfo;if(info)first=info.firstDay%7}catch{}
  weekLayout={lang,first};
  grid.replaceChildren(...weekdayLabels(first))
 }
 const offset=(start.getUTCDay()-weekLayout.first+7)%7;
 let leading=weekLayout.leading??0;
 // Align by moving only the vacant cells. Day 1 through 28 stay mounted
 // with their existing text regardless of the month's weekday offset.
 while(leading>offset){grid.children[7].remove();leading--}
 while(leading<offset){grid.insertBefore(node('span',''),grid.children[7]??null);leading++}
 weekLayout.leading=offset;
 const prefix=7+offset;
 while(grid.childElementCount>prefix+length)grid.lastElementChild.remove();
 while(grid.childElementCount<prefix+length)grid.append(node('span',String(grid.childElementCount-prefix+1)));
 const selected=grid.children[prefix+date.getDate()-1],previous=grid.querySelector('.chosen');
 if(previous!==selected){previous?.classList.remove('chosen');selected.classList.add('chosen')}
}
$('monthTitle').addEventListener('click',()=>{monthChoice=!$('monthView').open});
wideCalendar.addEventListener('change',()=>{if(monthChoice===null)$('monthView').open=!!birth||wideCalendar.matches});
let mathChoice=null;
$('math').querySelector('summary').addEventListener('click',()=>{mathChoice=!$('math').open});
// Only the current answer, today and the next anniversary are retained.
// Keep the live container in place when the selected date changes.
let displayedDates=null;
const dateChoices=document.querySelectorAll('[data-which]');
const dateLabels=['gregory','hijri','chinese','solar'];
function dateRows(list,values){
 if(!list.childElementCount)list.replaceChildren(...systems.map(()=>{
  const row=node('div');row.append(node('small'),node('span'));return row
 }));
 systems.forEach(([,name],i)=>{
  const row=list.children[i],label=L?L[dateLabels[i]]:name;
  calendarText(row.firstElementChild,label);
  calendarText(row.lastElementChild,values[i])
 })
}
function showDates(){
 if(!birth)which='today';
 const now=new Date();shownDate=iso(now);
 // One bounded set of civil dates, shared by the grid and both sets of
 // labels. Rebuild on edit, reset, midnight, language or time-zone change.
 const signature=[lang,activeZone,shownDate,birth?+birth:''].join('|');
 if(displayedDates?.signature!==signature){
  const dates={today:now},rows={};
  if(birth){
   dates.birth=birth;
   dates.next=shift(birth,12*(calendar(birth,now)[0]+1))
  }
  for(const key of Object.keys(dates))rows[key]=systems.map(([system])=>translated(dates[key],system));
  displayedDates={signature,rows,dates,titles:{}}
 }
 const {dates,rows,titles}=displayedDates;
 monthView(dates[which],titles[which]??=fmt(dates[which]));
 const expanded=mathChoice??!!birth;
 if($('math').open!==expanded)$('math').open=expanded;
 for(const button of dateChoices){
  const selected=button.dataset.which,disabled=!birth&&selected!=='today',pressed=String(selected===which);
  if(button.disabled!==disabled)button.disabled=disabled;
  if(button.getAttribute('aria-pressed')!==pressed)button.setAttribute('aria-pressed',pressed)
 }
 dateRows($('dates'),rows[which]);
 const rest=$('otherDates');
 if(!birth){if(rest.firstChild)rest.replaceChildren();return}
 let index=0;
 for(const key of ['birth','today','next']){
  if(key===which)continue;
  let group=rest.children[index++];
  if(!group){
   group=node('div');group.append(node('h3'),node('div',null,'dayList'));rest.append(group)
  }
  if(group.dataset.also!==key)group.dataset.also=key;
  const label=key==='birth'?copy.birthday:copy[key];
  calendarText(group.firstElementChild,label);
  dateRows(group.lastElementChild,rows[key])
 }
}
// Re-enable an announcement when the user asks for that particular value.
function liveValue(id,enabled){
 const el=$(id),priority=enabled?'polite':'off';
 if(el.getAttribute('aria-live')!==priority)el.setAttribute('aria-live',priority)
}
dateChoices.forEach(btn=>btn.onclick=()=>{liveValue('dates',true);which=btn.dataset.which;showDates()});
let comparing=false,shownDate='',birth=null,birthClock='',stamp='';
function set(id,value){if($(id).textContent!==value)$(id).textContent=value}
function compare(){
 const date=$('target').value,target=new Date(date+'T12:00');
 set('future',!date||!birth?'':date.length!==10||!$('target').validity.valid||iso(target)!==date?copy.invalid:date<iso(birth)?(L?L.before:'هذا التاريخ يسبق ميلادك'):phrase(calendar(birth,target)));
}
function birthBasis(d){
 const h=pad(d.getHours())+':'+pad(d.getMinutes())+(d.getSeconds()?':'+pad(d.getSeconds()):'');
 const isolate=s=>'\u2066'+s+'\u2069';
 const label=$('time').value?copy.at:h==='00:00'?copy.midnight:copy.missingMidnight;
 const items=[label+' '+isolate(h),isolate(activeZone)];
 // Compare wall clocks on both sides of a backwards transition. Include
 // half-hour and historic non-hour offsets without assuming a fixed DST.
 const offset=when=>+when-(serial(when)*day+((when.getHours()*60+when.getMinutes())*60+when.getSeconds())*1000+when.getMilliseconds());
 const delta=offset(new Date(+d+day))-offset(d);
 if(delta>0){
  const later=new Date(+d+delta);
  if(iso(later)===iso(d)&&later.getHours()===d.getHours()&&later.getMinutes()===d.getMinutes()&&later.getSeconds()===d.getSeconds()){
   const seconds=-offset(d)/1000,f=Math.abs(seconds);
   const utc='UTC'+(seconds<0?'-':'+')+pad(Math.floor(f/3600))+':'+pad(Math.floor(f/60)%60)+(f%60?':'+pad(f%60):'');
   items.push(copy.firstOccurrence+' '+isolate(utc))
  }
 }
 if(!$('time').value)items.push(copy.estimatedClock);
 return items.join(' · ')
}
// Only numbers for the current civil day. Invalidate with the date stamp
// on input, language, zone and local-day changes, and release on reset.
let clockBasis=null;
function liveTotal(index,value){
 if(clockBasis.totals[index]!==value){
  calendarText(cells[index],num(value));
  clockBasis.totals[index]=value
 }
}
function tick(now=new Date(),today=iso(now)){
 planClock();
 for(const id of ['other','birth'])if($(id).max!==today)$(id).max=today;
 if(!birth&&shownDate!==today)showDates();
 if(birth && today!==stamp)showGoal();
 if(!birth)return;
 if(stamp!==today){
 const [y,m,d]=calendar(birth,now),prev=shift(birth,y*12),next=shift(birth,(y+1)*12);
 clockBasis={months:y*12+m,prev:+prev,next:+next,birthday:serial(prev)===serial(now),totals:[]};
 stamp=today;showDates();
 set('age',phrase([y,m,d]));
 set('born',(L?L.born+' • ':'يوم ميلادك • ')+fmt(birth));
 set('birthday',fmt(next));
 for(const [id,date] of [['yearStart',prev],['yearEnd',next]]){
  const value=iso(date);$(id).dateTime=value;set(id,value)
 }
 set('turns',quantity(y+1,'year'));
 set('daysLeft',copy.calendarDays+' · '+num(serial(next)-serial(now)));
 $('birthdayStrip').hidden=false;
 updateExtras(now);
 $('upcoming').replaceChildren(...Array.from({length:5},(_,i)=>{
  const years=y+i+1, date=shift(birth,years*12);
  const li=document.createElement('li'),badge=document.createElement('span'),time=document.createElement('time');
  badge.textContent=years;time.dateTime=iso(date);time.textContent=fmt(date);
  li.append(badge,time);return li;
 }));
 const days=serial(now)-serial(birth),goal=(Math.floor(days/1000)+1)*1000;
 const when=new Date(birth);when.setDate(when.getDate()+goal);
 set('mark',quantity(goal,'day'));set('when',fmt(when));
 set('assumption',birthBasis(birth));
 }
 const {prev,next,months,birthday}=clockBasis;
 // The clock is a projection of wall time, never an incrementing counter.
 // Keep one set of text nodes while the result is open. Only format the
 // percentage and translated day unit when their displayed values change.
 const progress=Math.floor((now-prev)/(next-prev)*1000);
 if(progress!==clockBasis.progress){
  const label=(progress/10)+'%',bar=$('bar');
  if(bar.value!==progress/1000)bar.value=progress/1000;
  calendarText($('percent'),label);
  const description=label+' · '+copy.start+' '+$('yearStart').dateTime+' · '+copy.end+' '+$('yearEnd').dateTime;
  if(bar.getAttribute('aria-valuetext')!==description)bar.setAttribute('aria-valuetext',description);
  clockBasis.progress=progress
 }
 const sec=Math.max(0,Math.floor((now-birth)/1000));
 liveTotal(0,months);liveTotal(1,Math.floor(sec/604800));liveTotal(2,Math.floor(sec/86400));
 liveTotal(3,Math.floor(sec/3600));liveTotal(4,Math.floor(sec/60));liveTotal(5,sec);
 const left=Math.ceil((next-now)/1000);
 if(left!==clockBasis.left){
  const days=Math.floor(left/86400);
  if(days!==clockBasis.remainingDays){
   clockBasis.countLabel=(birthday?(L?L.happy+' ':'اليوم عيد ميلادك! '):'')+
    (L?L.left+' ':'المتبقي ')+quantity(days,'day')+' • ';
   clockBasis.remainingDays=days
  }
  calendarText($('count'),clockBasis.countLabel+pad(Math.floor(left/3600)%24)+':'+pad(Math.floor(left/60)%60)+':'+pad(left%60));
  clockBasis.left=left
 }
}
function clearResult(){
 if(birth||!$('gap').hidden)eraseResultText();
 clockBasis=null;
 cancelAnswerFocus();
 for(const id of ['yearStart','yearEnd']){set(id,'');$(id).removeAttribute('datetime')}
 $('bar').removeAttribute('aria-valuetext');
 $('gap').hidden=$('birthdayStrip').hidden=$('dateHint').hidden=true;
 for(const key of ['turns','daysLeft','dateHint'])set(key,'');
 which='today';birth=null;birthClock='';stamp='';$('results').hidden=$('more').hidden=true;showDates();set('msg','');set('future','')
 planClock()
}
function validClock(d,clock){
 return $('time').validity.valid&&(!clock||(/^\d{2}:\d{2}$/.test(clock)&&
   d.getHours()===Number(clock.slice(0,2))&&d.getMinutes()===Number(clock.slice(3,5))&&
   d.getSeconds()===0&&d.getMilliseconds()===0))
}
function sameBirth(){
 return !!birth&&!comparing&&$('birth').value===iso(birth)&&$('time').value===birthClock&&validClock(birth,birthClock)
}
function calculate(explicit){
 // The heading carries the result. A simultaneous live ISO date, calendar
 // or projection can interrupt it. Keep validation alerts independent.
 for(const id of ['dateHint','dates','reach','future'])liveValue(id,!explicit);
 if(explicit&&sameBirth()&&birth<=new Date()){
  if(which!=='birth'){which='birth';showDates()}tick();showResult();return
 }
 // Preparing a complete answer does not need a transient "today" page.
 // Validate before changing the visible date or creating calendar rows.
 const date=$('birth').value,clock=$('time').value,b=new Date(date+'T'+(clock||'00:00'));
 const valid=!comparing&&date.length===10&&date>='1800-01-01'&&Number.isFinite(+b)&&b<=new Date()&&iso(b)===date&&validClock(b,clock);
 if(!valid)clearResult();
 const inputDates=[civil($('birth').value),comparing?civil($('other').value):null].filter(Boolean);
 if(inputDates.length){set('dateHint',inputDates.map(iso).join('  ·  '));$('dateHint').hidden=false}
 if(!$('birth').value&&!explicit)return;
 if(comparing){comparePeople(explicit);return}
 if(!valid){
 set('msg',L?L.invalid:'اختر تاريخًا من عام 1800 حتى اليوم، ووقتًا لا يتجاوز اللحظة الحالية.');return}
 set('msg','');$('gap').hidden=true;stamp='';
 birth=b;birthClock=clock;which='birth';$('results').hidden=$('more').hidden=false;tick();compare();if(explicit)showResult()
};
let pendingAnswer=null;
function cancelAnswerFocus(){
 if(!pendingAnswer)return;
 pendingAnswer.abort();
 pendingAnswer=null
}
function focusAnswer(heading){
 cancelAnswerFocus();
 if(!androidBook){moveAnswerFocus(heading);return}
 // Keep the immediate scroll independent of accessibility focus. A WebView
 // can still be finishing the button activation on the first rendered frame.
 const task=pendingAnswer=new AbortController(),origin=document.activeElement;
 const options={capture:true,passive:true,signal:task.signal};
 for(const name of ['pointerdown','wheel','keydown','input','change','focusin','visibilitychange','pagehide'])
  window.addEventListener(name,cancelAnswerFocus,options);
 const top=scrollY;
 // A reader who left and returned before the host reply still owns the page.
 window.addEventListener('scroll',()=>{
  if(Math.abs(scrollY-top)>1)cancelAnswerFocus()
 },options);
 function afterRender(action){
  requestAnimationFrame(()=>{
   if(!task.signal.aborted)requestAnimationFrame(()=>{if(!task.signal.aborted)action()})
  })
 }
 function current(){
  return !document.hidden&&document.activeElement===origin&&!document.querySelector('dialog[open]')&&
   Math.abs(scrollY-top)<=1
 }
 whenAnswerDrawable(task.signal,()=>afterRender(()=>{
  if(!current()){cancelAnswerFocus();return}
  const position=heading.getBoundingClientRect().top;
  // Recheck the next presentation. Never pull the reader back after
  // a scroll, a different selection, or a change to the active pane.
  afterRender(()=>{
   cancelAnswerFocus();
   if(!current())return;
   const box=heading.getBoundingClientRect();
   if(box.height&&box.bottom>0&&box.top<innerHeight&&Math.abs(position-box.top)<=1)
    moveAnswerFocus(heading)
  })
 }))
}
function moveAnswerFocus(heading){
 // A screen reader may activate a visible control without moving DOM
 // focus off the previous answer. A deliberate repeat needs a new event.
 if(document.activeElement===heading)heading.blur();
 heading.focus({preventScroll:true})
}
function alignAnswer(){
 $('summary').scrollIntoView({block:'start',behavior:'instant'});
 // Keep the full date and edit action above the age whenever they fit.
 // With enlarged text in a short window, give the answer its own line
 // of sight, including room for the keyboard focus outline.
 const box=$('age').getBoundingClientRect();
 if(box.bottom>innerHeight-6||box.top<6)
  $('age').scrollIntoView({block:'start',behavior:'instant'});
 alignedY=scrollY;
 alignedEnd=alignedY+innerHeight
}
function showResult(){
 // A reader can query the bounds at the instant of focus. Move first,
 // so the heading is already inside the viewport at that instant.
 alignAnswer();
 focusAnswer($('age'));
 resultAnchor=true
}
// Android can retain the previous pixel offset as one column becomes two.
// Follow an explicitly focused result, never a reader who scrolled away.
let resultAnchor=false,viewWidth=innerWidth,resizeFrame=0,alignedY=0,alignedEnd=0;
function leftAnswer(){
 const box=$('age').getBoundingClientRect();
 return box.bottom<=0||box.top>=innerHeight
}
window.addEventListener('scroll',()=>{
 if(!resultAnchor||resizeFrame||innerWidth!==viewWidth)return;
 if(leftAnswer())resultAnchor=false
},{passive:true});
window.addEventListener('resize',()=>{
 if(viewWidth===innerWidth)return;
 viewWidth=innerWidth;
 if(!resultAnchor)return;
 cancelAnimationFrame(resizeFrame);
 resizeFrame=requestAnimationFrame(()=>{
  resizeFrame=requestAnimationFrame(()=>{
   // A mobile browser may adjust the scroll offset during rotation. The
   // visible range can still overlap the previous view of the answer.
   // A reader already in another section must not be pulled back.
   const overlap=scrollY<alignedEnd&&scrollY+innerHeight>alignedY;
   if(resultAnchor&&document.activeElement===$('age')&&birth&&!$('calculator').hidden&&!$('results').hidden&&
     (overlap||!leftAnswer()))
    alignAnswer();
   else resultAnchor=false;
   resizeFrame=0
  })
 })
});
$('editDate').onclick=()=>{
 $('birth').focus({preventScroll:true});$('form').scrollIntoView({block:'center'})
};
// Some WebViews announce an untouched required date as an error. Keep
// native validation, including the required flag and both range limits.
function startDateEntry(field){
 field.setAttribute('aria-invalid','false')
}
for(const id of ['birth','personDate']){
 const field=$(id);
 const useNative=()=>field.removeAttribute('aria-invalid');
 if(!field.value&&!field.validity.badInput)startDateEntry(field);
 for(const name of ['input','change','invalid'])field.addEventListener(name,useNative);
 field.form.addEventListener('submit',useNative);
 field.form.addEventListener('reset',()=>startDateEntry(field));
 // Programmatic changes (examples, stored entries) need not fire input.
 field.addEventListener('focus',()=>{
  if(field.value||field.validity.badInput)useNative()
 })
}
$('form').oninput=$('form').onchange=e=>{
 if(e?.target===$('birth'))linkedBirth=null;
 // Native controls commonly dispatch input and change for the same value.
 // Only coalesce the second event when it denotes the same local instant.
 if(e?.type==='change'&&sameBirth()&&birth<=new Date()&&stamp===iso(new Date())&&
    +birth===+new Date($('birth').value+'T'+(birthClock||'00:00')))return;
 calculate(false)
};
$('gregOpen').onclick=()=>{
 const target=comparing&&$('birth').value&&!$('other').value?$('other'):$('birth');
 target.focus();try{target.showPicker?.()}catch{}
};
$('form').onsubmit=e=>{e.preventDefault();calculate(true)};
$('target').oninput=$('target').onchange=()=>{liveValue('future',true);compare()};
$('example').onclick=()=>{linkedBirth=null;$('birth').value='2000-02-29';$('time').value='08:30';if(comparing)$('other').value='2003-05-01';calculate(true)};
function eraseResultText(){
 for(const id of ['born','age','birthday','mark','when','assumption','gapAge','gapDays','older','percent','count','reach','distance'])set(id,'');
 cells.forEach(cell=>cell.textContent='');$('upcoming').replaceChildren();$('bar').value=0;
 resetExtras()
}
$('reset').onclick=()=>{
 linkedBirth=null;
 $('form').reset();$('digits').reset();$('goal').value='';$('target').value='';clearResult();
 monthStarts.clear();$('birth').focus();
};
const nodes=['#reset','h1','.hero>p','#form label:first-child','#form label:nth-child(2)','#form button','#inputPane>.line small','#example','#summary span','#calendars h2','[data-which=birth]','[data-which=today]','[data-which=next]','#calendars>small','#unitsTitle','#celebrate','#milestone','#more label','#math summary'].map(q=>document.querySelector(q).firstChild);
nodes.push(document.querySelector('#math').lastChild,...cells.map(v=>v.nextElementSibling.firstChild));

const bindings="reset title intro birthLabel time calculate local example percent dates birthday today next note numbers party milestone target help rules months weeks days hours minutes seconds".split(" ");
function translateTools(){
 if(locale!==catalog[lang].tag){
  dayFormats.clear();numberFormats.clear();unitFormats.clear()
 }
 copy=catalog[lang]; L=lang==='ar'?null:copy;locale=copy.tag;
 document.documentElement.lang=lang;document.documentElement.dir=['ar','ckb'].includes(lang)?'rtl':'ltr';
 document.querySelector('header strong').firstChild.nodeValue=L?'AgeBloom':'عُمري ';
 document.querySelector('header small').hidden=!!L;
 nodes.forEach((node,i)=>node.nodeValue=copy[bindings[i]]);
 $('language').setAttribute('aria-label',copy.language);
 $('bar').setAttribute('aria-label',copy.percent);
 document.querySelector('#calendars .tabs').setAttribute('aria-label',copy.dates);
 document.querySelectorAll('[data-t]').forEach(n=>{
  const label=copy[n.dataset.t];
  if(n.textContent!==label)n.textContent=label
 });
 if($('about').open)renderPolicy();
 $('language').options[0].textContent=copy.system;
 for(const [id,key] of Object.entries({single:'mine',pair:'pair',otherTitle:'second',typeDate:'type',entryTitle:'type',useDate:'use',cancel:'cancel',goalTitle:'goal',aboutTitle:'about',aboutLink:'about',closeAbout:'close',credit:'credit',privacy:'privacy',byline:'byline'}))set(id,copy[key]);
 $('theme').setAttribute('aria-label',copy.theme);
 $('aboutOpen').title=copy.about;
 $('who').options[0].textContent=copy.first;
 $('who').options[1].textContent=copy.second;
 $('who').setAttribute('aria-label',copy.type);
 ['dd','mm','yyyy'].forEach((id,i)=>set(id+'Label',[copy.day,copy.month,copy.year][i]));
 translateMode();
 set('upcomingTitle',copy.upcoming);
 const marks={
  single:'M4 5h16v16H4zM8 3v4m8-4v4M4 10h16M8 14h2m4 0h2M8 17h2',
  pair:'M4 7h16l-4-4M20 17H4l4 4',
  durationTab:'M5 3h14M5 21h14M7 3v4l5 5-5 5v4M17 3v4l-5 5 5 5v4',
  peopleTab:'M9 4a4 4 0 1 0 0 8 4 4 0 1 0 0-8M2 21v-2c0-7 14-7 14 0v2M16 5a4 4 0 0 1 0 7M18 15q4 1 4 6'
 };
 for(const [id,d] of Object.entries(marks)){
  if($(id).querySelector('svg'))continue;
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),path=document.createElementNS(svg.namespaceURI,'path');
  for(const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))svg.setAttribute(k,v);
  path.setAttribute('d',d);svg.append(path);$(id).prepend(svg);
 }
 showGoal();
}
function translateMode(){
 for(const [i,key] of [[1,'heading'],[2,'hint'],[3,'first'],[5,'gap']]){
  const text=comparing?copy[key]:copy[bindings[i]];
  if(nodes[i].nodeValue!==text)nodes[i].nodeValue=text
 }
}
function mode(pair){
 cancelAnswerFocus();
 panel('calculator');
 if(!pair&&sameBirth()&&birth<=new Date()){
  if(which!=='birth'){which='birth';showDates()}
  tick();retainPosition();return
 }
 comparing=pair;
 $('time').parentElement.hidden=pair;
 $('otherLabel').hidden=!pair;
 $('single').setAttribute('aria-pressed',String(!pair));
 $('pair').setAttribute('aria-pressed',String(pair));
 $('whoBox').hidden=!pair;
 $('form').classList.toggle('two',pair);
 translateMode();calculate(false);
 retainPosition();
}
$('single').onclick=()=>mode(false);
$('pair').onclick=()=>mode(true);
function civil(value){
 if(!/^\d{4}-\d{2}-\d{2}$/.test(value)||value<'1800-01-01'||value>iso(new Date()))return null;
 const d=new Date(value+'T12:00');
 return iso(d)===value?d:null;
}
function comparePeople(explicit){
 const a=civil($('birth').value),b=civil($('other').value);
 if(!a||!b){
   if(explicit||($('birth').value&&!a)||($('other').value&&!b))set('msg',copy.invalid);
   return;
 }
 const days=Math.abs(serial(b)-serial(a));
 set('older',a<b?copy.older1:b<a?copy.older2:copy.same);
 set('gapAge',days?phrase(a<b?calendar(a,b):calendar(b,a)):quantity(0,'day'));
 set('gapDays',copy.elapsed+' · '+num(days));
 $('gap').hidden=false;
 if(explicit){$('gap').scrollIntoView({block:'center',behavior:'instant'});focusAnswer($('gapAge'))}
}
function latin(value){
 return value.replace(/[٠-٩۰-۹]/g,c=>String(c.charCodeAt(0)&15));
}
function showGoal(){
 const v=latin($('goal').value);
 const valid=/^[0-9]{1,3}$/.test(v)&&Number(v)<=150;
 document.querySelectorAll('[data-years]').forEach(b=>b.setAttribute('aria-pressed',String(valid&&Number(v)===Number(b.dataset.years))));
 set('distance','');set('reach','');
 if(!birth||!v)return;
 if(!valid){set('reach','0 – 150');return}
 const d=shift(birth,Number(v)*12),days=serial(d)-serial(new Date());
 set('reach',fmt(d));set('distance',days===0?copy.today:(days>0?copy.remaining:copy.ago)+' · '+num(Math.abs(days)));
}
function readGoal(){liveValue('reach',true);showGoal()}
$('goal').oninput=readGoal;
document.querySelectorAll('[data-years]').forEach(b=>b.onclick=()=>{$('goal').value=b.dataset.years;readGoal()});
function fillDigits(){
 const [year,month,date]=$($('who').value).value.split('-');
 $('dd').value=date||'';$('mm').value=month||'';$('yyyy').value=year||'';
 set('entryError','');
}
$('who').onchange=fillDigits;
// A click need not focus its button. Set the return target before
// showModal: a queued close event may run after the user's next action.
for(const id of ['typeDate','hijriOpen','aboutOpen','aboutLink']){
 const opener=$(id);
 opener.addEventListener('click',()=>{
  // A tap on a partially visible date button must leave room for its
  // focus outline when the dialog closes. Align it before opening so a
  // delayed close event cannot move a later action or a confirmed result.
  if(id==='typeDate'||id==='hijriOpen'){
   opener.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'})
  }
  if(document.activeElement!==opener)opener.focus()
 },true)
}
$('typeDate').onclick=()=>{
 $('who').value=comparing&&$('birth').value&&!$('other').value?'other':'birth';
 fillDigits();$('entry').showModal();$('dd').focus();$('dd').select();
};
function enteredDate(){
 const [dd,mm,year]=['dd','mm','yyyy'].map(id=>latin($(id).value));
 if(!/^\d{1,2}$/.test(dd)||!/^\d{1,2}$/.test(mm)||!/^\d{4}$/.test(year))return null;
 const v=year+'-'+pad(mm)+'-'+pad(dd);
 return civil(v)?v:null
}
// Only dismiss an existing alert once the whole correction is valid.
// Announcements, focus changes and applying the draft wait for confirmation.
$('digits').oninput=()=>{
 if($('entryError').textContent&&enteredDate())set('entryError','')
};
$('digits').onsubmit=e=>{
 e.preventDefault();
 const v=enteredDate();
 if(!v){set('entryError',copy.invalid);return}
 if($('who').value==='birth')linkedBirth=null;
 $($('who').value).value=v;
 $('entry').close();confirmEnteredDate()
};
// Only intentional confirmation moves focus. Typing, correcting a date
// in place or dismissing the dialog must not pull the page away.
function confirmEnteredDate(){
 if(comparing&&(!$('birth').value||!$('other').value)){
  calculate(false);
  const field=$('birth').value?$('other'):$('birth');
  field.focus({preventScroll:true});field.scrollIntoView({block:'center'});
  return
 }
 calculate(true);
 if($('msg').textContent){
  const field=!civil($('birth').value)?$('birth'):comparing?$('other'):$('time');
  field.focus({preventScroll:true});field.scrollIntoView({block:'center'})
 }
}
// A keyboard or rotation can shorten an open dialog while focus stays put.
// Adjust only that dialog. Do not refocus, inspect the value or move the page.
let editorFrame=0;
function keepDialogEditorVisible(){
 const field=document.activeElement;
 if(document.hidden||!(field instanceof HTMLInputElement)||!['text','password'].includes(field.type))return;
 const dialog=field.closest('dialog[open]');
 if(!dialog)return;
 cancelAnimationFrame(editorFrame);
 editorFrame=requestAnimationFrame(()=>{
  editorFrame=0;
  if(document.hidden||!dialog.open||document.activeElement!==field)return;
  const view=window.visualViewport;
  if(view&&view.scale>1)return; // Leave a manually zoomed viewport under user control.
  const box=dialog.getBoundingClientRect(),rect=field.getBoundingClientRect();
  const start=box.top+dialog.clientTop,offset=view?view.offsetTop:0;
  const top=Math.max(start,offset);
  const bottom=Math.min(start+dialog.clientHeight,offset+(view?view.height:innerHeight));
  if(bottom<=top||!rect.height)return;
  const spare=Math.max(0,bottom-top-rect.height),pad=Math.min(6,spare/2);
  if(rect.top>=top+pad&&rect.bottom<=bottom-pad)return;
  dialog.scrollTop+=rect.top-top-spare/3
 })
}
window.addEventListener('resize',keepDialogEditorVisible);
window.visualViewport?.addEventListener('resize',keepDialogEditorVisible);
// The browser can queue close until after the next open. A stale event
// must not clear a new password, a fresh selection or a replacement draft.
function afterClose(id,cleanup){
 const dialog=$(id);
 dialog.onclose=()=>{if(!dialog.open)cleanup()}
}
afterClose('entry',()=>{
 $('digits').reset();set('entryError','');
 if(document.activeElement===document.body)$('typeDate').focus()
});
$('cancel').onclick=()=>$('entry').close();
function renderPolicy(){
 set('storageInfo',androidBook?copy.androidStorage:copy.webStorage);
 set('privacyUse',copy.privacyUse);
 set('privacyScope',androidBook?copy.privacyDevice:copy.privacyHost)
}
for(const id of ['aboutOpen','aboutLink'])$(id).onclick=()=>{
 renderPolicy();$('policy').open=false;$('about').showModal();$('about').scrollTop=0
};
afterClose('about',()=>{$('policy').open=false});
$('closeAbout').onclick=()=>$('about').close();
function bloomBack(){
 const handingOff=!!pendingAnswer;
 cancelAnswerFocus();
 const modal=document.querySelector('dialog[open]');if(modal){modal.close();return true}
 if(window.scrollY>20){
  const focused=document.activeElement;
  window.scrollTo(0,0);
  if(!$('calculator').hidden&&(handingOff||$('readingPane').contains(focused))){
   resultAnchor=false;
   const control=$('form').querySelector('button');
   control.focus({preventScroll:true});
   control.scrollIntoView({block:'nearest',behavior:'instant'})
  }
  return true
 }
 if(comparing||$('calculator').hidden){mode(false);return true}
 return false;
}
function dark(enabled){
 document.documentElement.classList.toggle('dark',enabled);
 $('theme').setAttribute('aria-pressed',String(enabled));
 $('theme').querySelector('path').setAttribute('d',enabled?'M17 12a5 5 0 1 0-10 0a5 5 0 1 0 10 0M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2':'M20.7 14A9 9 0 0 1 10 3.3 9 9 0 1 0 20.7 14Z');
}
function refreshCivilTime(z,now){
 activeZone=z;lastOffset=now.getTimezoneOffset();dayFormats.clear();
 displayedDates=null;
 const previous=which;
 calculate(false);
 if(birth){which=previous;showDates();if($('cardBox').open)drawCard()}
 else if($('cardBox').open){clearArt();$('cardBox').close()}
 if(!$('people').hidden)renderPeople();
 durationResult();tick()
}
let lastOffset=new Date().getTimezoneOffset();
let clockId=null,clockFast=false,away=false;
function stopClock(){
 if(clockId!==null)clearTimeout(clockId);
 clockId=null
}
function planClock(){
 if(away||document.hidden){stopClock();return}
 const fast=!!birth&&!$('calculator').hidden;
 if(clockId!==null&&clockFast===fast)return;
 stopClock();clockFast=fast;
 // Track wall-clock boundaries. No polling while the page is hidden.
 // Idle panels only need a civil minute (including a new local day).
 const unit=fast?1000:60000;
 // Target the boundary itself. The callback reads wall time again, even
 // after a suspended, late or early wake, and never increments a counter.
 clockId=setTimeout(wakeClock,unit-Date.now()%unit)
}
function wakeClock(){
 clockId=null;
 if(document.hidden||away)return;
 const clock=new Date(),today=iso(clock);
 try{
  if(today!==shownDate||clock.getTimezoneOffset()!==lastOffset||birth&&birth>clock){
   refreshCivilTime(systemZone(),clock)
  }else if(!$('calculator').hidden&&birth)tick(clock,today)
 }finally{planClock()}
}
function resumeClock(){
 if(document.hidden||away){stopClock();return}
 const z=systemZone(),now=new Date();
 if(z===activeZone&&iso(now)===shownDate&&now.getTimezoneOffset()===lastOffset&&(birth?birth<=now:!$('birth').value&&!$('other').value)){
  // Returning to People or Duration only requires the civil minute timer.
  // mode() recomputes visible totals synchronously before the next paint.
  if(birth&&$('calculator').hidden)planClock();
  else tick(now);
  return
 }
 refreshCivilTime(z,now)
}
document.addEventListener('visibilitychange',resumeClock);
document.addEventListener('panelchange',planClock);
window.addEventListener('pagehide',()=>{away=true;stopClock()});
window.addEventListener('pageshow',e=>{away=false;if(e.persisted)resumeClock();else planClock()});
