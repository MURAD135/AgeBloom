"""A lost renderer needs an independent localized screen even if no browser can be created."""
from pathlib import Path
import xml.etree.ElementTree as ET
import json,re
ROOT=Path(__file__).resolve().parent
LANGS={p.stem for p in (ROOT/'web').glob('*.json')}
assert len(LANGS)==17
root=ROOT/'android/src/main'
all_prompts=set()
for code in sorted(LANGS):
    suffix='' if code=='en' else '-b+ckb' if code=='ckb' else '-'+code
    path=root/'res'/('values'+suffix)/'recovery.xml'
    assert path.is_file(),code+' missing native recovery'
    labels=ET.parse(path).findall('string')
    d={s.get('name'):s.text for s in labels}
    assert len(d)==len(labels)==5
    assert {'render_heading','render_help','render_retry','render_close','render_byline'}==set(d)
    assert all(x and x.strip()==x and not re.search(r'[%@<>{}]|://|\.com\b',x) for x in d.values()),code
    assert not any(x in d['render_help'] for x in ['Test One','Unsaved','2000-','DemoBackup','SQLite'])
    owner='مراد عدنان خيون' if code=='ar' else 'Murad Adnan Khayoon'
    assert owner in d['render_byline'],code
    assert d['render_retry']!=d['render_close']
    assert d['render_help'] not in all_prompts
    all_prompts.add(d['render_help'])
    assert d['render_byline'].replace("\\'","'")==json.loads((ROOT/'web'/(code+'.json')).read_text(encoding='utf8'))['byline']
for f in (root/'java').rglob('*.java'):
    txt=f.read_text(encoding='utf8')
    assert 'getWebViewRenderProcess(' not in txt and '.terminate()' not in txt and 'chrome://crash' not in txt
    assert 'setWebContentsDebuggingEnabled(true)' not in txt
print("PASS native recovery resources",len(all_prompts),"languages, localized credits and no lab termination in app")
