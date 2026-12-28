"""Compile the versioned offline page with Python 3. No network or runtime imports."""
from pathlib import Path
import json,re,base64,hashlib
root=Path(__file__).parent
web=root/'web'
def read(n):return (web/n).read_text(encoding='utf8')
langs='ar en ckb fr tr es de it pt nl pl ro el sv uk cs ru'.split()
catalog={key:json.loads(read(key+'.json')) for key in langs}
for key,labels in catalog.items():
 if set(labels)!=set(catalog['ar']) or any(not v.strip() for v in labels.values()):raise ValueError(key)
 if len(labels['animals'].split())!=12:raise ValueError('Zodiac '+key)
gradle=(root/'android/build.gradle').read_text()
version=re.search(r"versionName '([^']+)'",gradle)[1]
code=re.search(r"versionCode (\d+)",gradle)[1]
html=read('shell.html').replace('%%STYLE%%',read('style.css')).replace('%%PANELS%%',read('panels.html'))
# Keep the ornament in the offline page. Each petal occupies 27% by 49%
# of the square, with its stroke inset and its tip at the shared centre.
petals=''.join(f'<ellipse cx="100" cy="51" rx="26.2" ry="48.2" transform="rotate({angle} 100 100)"/>' for angle in range(0,360,30))
html=html.replace('%%PETALS%%',petals)
html=html.replace('%%VERSION%%',version).replace('%%CODE%%',code)
html=html.replace('%%EXTRA%%',read('extras.html')).replace('%%WIDE%%',read('adaptive.css'))
scripts=['calculator.js','people.js','lunar.js','extras.js','vault.js','native.js','startup.js']
html+='\n<script>\nconst catalog='+json.dumps(catalog,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';\n'+'\n'.join(read(js) for js in scripts)+'\n</script></html>\n'
body=html.split('<script>',1)[1].split('</script>',1)[0]
digest=base64.b64encode(hashlib.sha256(body.encode('utf8')).digest()).decode('ascii')
html=html.replace("script-src 'unsafe-inline'","script-src 'sha256-"+digest+"'")
if '%%' in html or "script-src 'unsafe-inline'" in html:raise ValueError('Incomplete page')
(root/'index.html').write_text(html,encoding='utf8',newline='\n')
print(version,code,len(catalog),len(catalog['ar']),len(html.encode()))
