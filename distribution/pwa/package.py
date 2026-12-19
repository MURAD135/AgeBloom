"""Build a separate, project-subpath PWA package from the matching verified static Pages directory. No network."""
from pathlib import Path
from hashlib import sha256
from base64 import b64encode
import json,sys,zipfile,re,struct,shutil
source=Path(__file__).resolve().parent
pages,icon,target=map(Path,sys.argv[1:4])
if target.exists():raise SystemExit('Refusing to overwrite a previous build')
target.mkdir(parents=True)
out=target/'PWA'
out.mkdir()
def write(filename,payload):
 if not isinstance(payload,bytes):payload=payload.encode('utf8')
 with (out/filename).open('xb') as f:f.write(payload)
def encoded(text):
 return json.dumps(text,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sri(content):
 return 'sha256-'+b64encode(sha256(content).digest()).decode()
def once(s,find,replace):
 assert s.count(find)==1,find
 return s.replace(find,replace)
shapes={192:'c022c0273cf6cf747e6b81eb6d1ea174b83e74da6e285f0f2fde9494859567c1',
        180:'19759b904b41445f0ba7bc3611e60c014cf5a41ceee83dbb9d9a91ff128e3bfe',
        512:'5d7c29260247b05c6ff884aba2f200672b24c37f1e0278637d7ee52af2315b98'}
for size,digest in shapes.items():
 name=f'icon-{size}.png'
 blob=(icon if size==512 else source/name).read_bytes()
 assert struct.unpack('>II',blob[16:24])==(size,size) and sha256(blob).hexdigest()==digest
 write(name,blob)
manifest={"id":"./","name":"AgeBloom · عُمري","short_name":"AgeBloom","scope":"./","start_url":"./index.html",
 "lang":"ar","dir":"rtl","display":"standalone","background_color":"#f6f6ef","theme_color":"#0e483d",
 "description":"حساب العمر والفترات وعرض التواريخ بأربعة تقويمات على جهازك.",
 "icons":[{"src":f"./icon-{s}.png","sizes":f"{s}x{s}","type":"image/png","purpose":"any"} for s in [192,512]]}
write('app.webmanifest',encoded(manifest)+'\n')
body=(pages/'index.html').read_text(encoding='utf8')
original=body.split('<script>',1)[1].split('</script>',1)[0]
assert "script-src '"+sri(original.encode())+"'" in body
addition="""
(()=>{
 const notice=document.getElementById('offlineUnavailable');
 const messages=%%NOTICE%%;
 const update=()=>{notice.textContent=messages[document.documentElement.lang]||messages.en};
 document.addEventListener('translated',update);update();
 const unavailable=()=>{notice.hidden=false};
 if(!isSecureContext||!('serviceWorker' in navigator)||!(location.protocol==='https:'||location.hostname==='127.0.0.1'||location.hostname==='localhost')){
  unavailable();return
 }
 window.addEventListener('load',async()=>{
  try{
   const reg=await navigator.serviceWorker.register('./offline.js',{scope:'./',updateViaCache:'none'});
   const worker=reg.installing||reg.waiting||reg.active;
   if(!worker){unavailable();return}
   const check=()=>{
    if(worker.state==='activated'||reg.active?.state==='activated')notice.hidden=true;
    else if(worker.state==='redundant')unavailable()
   };
   worker.addEventListener('statechange',check);
   check()
  }catch{unavailable()}
 },{once:true})
})();
"""
messages=json.loads((source/'status.json').read_text(encoding='utf8'))
catalog=json.JSONDecoder().raw_decode(original.split('const catalog=',1)[1])[0]
assert set(messages)==set(catalog) and all(len(v)>40 for v in messages.values())
addition=once(addition,'%%NOTICE%%',encoded(messages).replace('<','\\u003c'))
meta='<link rel="manifest" href="./app.webmanifest"><link rel="apple-touch-icon" href="./icon-180.png"><link rel="icon" type="image/png" href="./icon-192.png"><meta name="theme-color" content="#0e483d">\n'
body=once(body,'<title>',meta+'<title>')
body=once(body,"default-src 'none';","default-src 'none'; img-src 'self'; manifest-src 'self'; worker-src 'self';")
body=once(body,'</header>','</header><p role="status" id="offlineUnavailable" style="padding:12px 16px;border-radius:12px;background:var(--soft);color:var(--ink);overflow-wrap:anywhere" hidden></p>')
body=once(body,'</script>',addition+'</script>')
body=once(body,sri(original.encode()),sri((original+addition).encode()))
assert body.count('<script>')==1 and "script-src 'unsafe-inline'" not in body
write('index.html',body)
policy=(pages/'privacy.html').read_text(encoding='utf8')
policy=once(policy,'<section><h2>الاستضافة والملفات</h2>','''<section><h2>العمل دون اتصال</h2>
<p>يطلب المتصفح عند الإعداد والتحديث ملفات التطبيق وأيقوناته وصفحة الخصوصية من المضيف. يحفظ التطبيق نسخة محلية من هذه الملفات العامة فقط، ولا يضع سجل الأشخاص أو النسخ الاحتياطية في ذاكرة التخزين المؤقت لهذه الملفات. تتطلب الزيارة الأولى اتصالًا. قد يزيل المتصفح النسخة المحلية. أغلق نوافذ التطبيق وافتحه مجددًا لتفعيل التحديث المكتمل.</p>
<p>استخدام التطبيق المثبّت يعتمد على مخزن الموقع في ملف المتصفح. احتفظ بنسخة احتياطية مشفّرة قبل إزالة التطبيق أو مسح بيانات الموقع. لا تعتمد على الذاكرة المؤقتة لحفظ دفتر الأشخاص.</p></section>
<section><h2>الاستضافة والملفات</h2>''')
policy=once(policy,'<section><h2>Hosting and files</h2>','''<section><h2>Offline use</h2>
<p>Setup and update requests go to the host. The offline cache contains only public app files, icons and this notice. It excludes your People list and exported backups. Initial setup needs a connection. The browser may evict cached resources. Close the app windows and reopen to use a completed update.</p>
<p>The installed web app uses site storage in its browser profile. Make an encrypted backup before removing the app or clearing site data. The offline cache does not back up People.</p></section>
<section><h2>Hosting and files</h2>''')
write('privacy.html',policy)
types={'.html':'text/html; charset=utf-8','.png':'image/png','.webmanifest':'application/manifest+json; charset=utf-8'}
assets=[dict(path=f.name,integrity=sri(f.read_bytes()),type=types[f.suffix],bytes=f.stat().st_size) for f in sorted(out.iterdir())]
assert len(assets)==6
code=once((source/'sw-template.js').read_text(encoding='utf8'),'%%FILES%%',encoded(assets))
generation=sha256(code.encode()).hexdigest()
write('offline.js',once(code,'%%GENERATION%%',generation))
write('.nojekyll',b'')
archive=target/'AgeBloom-PWA.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for item in sorted(out.iterdir()):
  info=zipfile.ZipInfo(item.name);info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,item.read_bytes())
with zipfile.ZipFile(archive) as z:
 assert not z.testzip() and len(z.namelist())==8 and all(z.read(k)==(out/k).read_bytes() for k in z.namelist())
print('Verified eight static assets and archive',sha256(archive.read_bytes()).hexdigest(),'generation',generation)
