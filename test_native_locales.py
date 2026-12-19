"""Native fallback and renderer recovery must both work without downloaded language splits."""
from pathlib import Path
import xml.etree.ElementTree as ET
import re, json
src=Path(__file__).resolve().parent
res=src/'android/src/main/res'
languages={f.stem for f in (src/'web').glob('*.json')}
assert len(languages)==17
failure=[]
names={'app_name','author','basic_result','basic_heading','basic_pick','basic_help','basic_privacy',
       'render_heading','render_help','render_retry','render_close','render_byline'}
for lang in sorted(languages):
    suffix='' if lang=='en' else '-b+ckb' if lang=='ckb' else '-'+lang
    directory=res/('values'+suffix)
    texts={}
    for f in directory.glob('*.xml'):
        for node in ET.parse(f).findall('string'):
            if node.get('translatable')=='false':continue
            key=node.get('name')
            assert key not in texts and node.text and node.text.strip(),(key,lang)
            texts[key]=node.text
    missing=names-set(texts)
    if missing:
        failure.append((lang,sorted(missing)))
        continue
    catalog=json.loads((src/'web'/(lang+'.json')).read_text(encoding='utf8'))
    assert texts['author']==catalog['credit'] and texts['render_byline']==catalog['byline']
    assert texts['app_name']==('عُمري' if lang=='ar' else 'AgeBloom')
    assert re.findall(r'%\d\$[ds]',texts['basic_result'])==['%1$s','%2$d','%3$d','%4$d']
    assert 'WebView' in texts['basic_help'] and 'Chrome' in texts['basic_help']
    assert len(texts['basic_privacy'])>30
print('Native catalogs',len(languages),'missing',len(failure),failure[:2])
assert not failure
config=(src/'android/build.gradle').read_text(encoding='utf8')
assert re.search(r'bundle\s*\{\s*language\s*\{\s*enableSplit\s*=\s*false',config),'Language splits must not require network for the language picker'
print('PASS all basic calculator and recovery labels with language resources packaged together')
