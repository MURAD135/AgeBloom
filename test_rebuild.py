"""Prove source parity without changing the published or working page."""
import json,sys,tempfile,subprocess,shutil,zipfile,hashlib
from pathlib import Path
src=Path(__file__).resolve().parent
page=(src/'index.html').read_bytes()
locales=json.JSONDecoder().raw_decode(page.decode().split('const catalog=',1)[1])[0]
assert len(locales)==17
for k,labels in locales.items():
    assert labels==json.loads((src/'web'/(k+'.json')).read_text(encoding='utf8')),k
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    shutil.copytree(src/'web',root/'web')
    shutil.copy2(src/'assemble.py',root)
    (root/'android').mkdir()
    shutil.copy2(src/'android/build.gradle',root/'android')
    subprocess.run([sys.executable,'-I',str(root/'assemble.py')],cwd=root,check=True)
    assert page==(root/'index.html').read_bytes(), 'generated document differs'
for f in sys.argv[1:]:
    with zipfile.ZipFile(f) as z:
        assert z.testzip() is None
        prefix='base/' if f.endswith('.aab') else ''
        assert z.read(prefix+'assets/index.html')==page,f
print('PASS 17 locale files and generated page SHA-256',hashlib.sha256(page).hexdigest())
