"""Produce local Pages and offline packages, with no network or publishing step."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json,re,subprocess,sys,zipfile
here=Path(__file__).resolve().parent
app=here.parent
def build(target):
    gradle=(app/'android/build.gradle').read_text(encoding='utf8')
    version=re.search(r"versionName '([^']+)'",gradle)[1]
    code=re.search(r"versionCode (\d+)",gradle)[1]
    src=(app/'index.html').read_text(encoding='utf8')
    if version not in src or src.count('<script>')!=1:
        raise ValueError('Run assemble.py before packaging')
    script=src.split('<script>')[1].split('</script>')[0].encode()
    signature=base64.b64encode(sha256(script).digest()).decode()
    if "script-src 'sha256-"+signature+"'" not in src:
        raise ValueError('Unexpected JavaScript digest')
    locales=json.JSONDecoder().raw_decode(script.decode().split('const catalog=',1)[1])[0]
    if len(locales)!=17 or any(json.loads((app/'web'/(key+'.json')).read_text(encoding='utf8'))!=values for key,values in locales.items()):
        raise ValueError('Stale or missing catalog')
    target.mkdir(parents=True,exist_ok=False)
    pages=target/'Pages'
    pages.mkdir()
    (target/'Android').mkdir()
    # These are draft review dates, not privacy policy effective dates.
    tokens={'CSS':(here/'templates/Privacy.css').read_text(encoding='utf8'),
            'VERSION':version,'BUILD':code,'AR_DATE':'20 ديسمبر 2026','EN_DATE':'20 December 2026'}
    for template,destination in [('PolicyAndroid.html',target/'Android/Privacy-draft.html'),('PolicyWeb.html',pages/'privacy.html')]:
        text=(here/'templates'/template).read_text(encoding='utf8')
        for key,v in tokens.items():text=text.replace('%%'+key+'%%',v)
        if '%%' in text or '<script' in text:raise ValueError('Invalid policy page')
        destination.write_text(text,encoding='utf8',newline='\n')
    link='<a style="color:inherit;padding:10px;display:inline-flex;align-items:center;min-height:48px" href="./privacy.html"><bdi lang="ar">خصوصية الويب</bdi> · <bdi lang="en">Web privacy</bdi></a>'
    if src.count('</footer>')!=1:raise ValueError('Page layout has changed')
    content=src.replace('</footer>',link+'</footer>')
    if content.split('<script>')[1]!=src.split('<script>')[1]:raise ValueError('Script changed')
    (pages/'index.html').write_text(content,encoding='utf8',newline='\n')
    (pages/'.nojekyll').touch()
    file=target/'AgeBloom-Pages.zip'
    with zipfile.ZipFile(file,'x',zipfile.ZIP_DEFLATED) as bundle:
        for p in sorted(pages.iterdir()):
            meta=zipfile.ZipInfo(p.name)
            meta.compress_type=zipfile.ZIP_DEFLATED
            bundle.writestr(meta,p.read_bytes())
    with zipfile.ZipFile(file) as bundle:
        assert not bundle.testzip() and set(bundle.namelist())=={'.nojekyll','index.html','privacy.html'}
        assert all(bundle.read(n)==(pages/n).read_bytes() for n in bundle.namelist())
    print('Verified static site',version,sha256(file.read_bytes()).hexdigest(),flush=True)
    subprocess.run([sys.executable,'-I',str(here/'pwa/package.py'),str(pages),
                    str(here/'pwa/icon-512.png'),str(target/'offline')],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path,help='A new directory for local packages')
    build(parser.parse_args().destination.resolve())
