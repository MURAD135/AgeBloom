"""Run the root regression suite in isolated Chromium, without changing individual acceptance checks."""
import os, runpy, subprocess, sys, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]

def run_single(filename):
    from playwright.sync_api import BrowserType
    path=Path(filename).resolve()
    if path.parent!=root or not path.match('test_*.py'):
        raise ValueError('Unexpected test module')
    launch=BrowserType.launch
    def launch_checked(self,*args,**kwargs):
        if self.name=='chromium':
            kwargs['chromium_sandbox']=True
        return launch(self,*args,**kwargs)
    BrowserType.launch=launch_checked
    sys.argv=[str(path)]
    runpy.run_path(str(path),run_name='__main__')

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--case':
        run_single(sys.argv[2])
    elif len(sys.argv)!=1:
        raise SystemExit('Run with no arguments for all checks')
    else:
        cases=sorted(root.glob('test_*.py'))
        if not os.environ.get('CHROMIUM_PATH'):
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                os.environ['CHROMIUM_PATH']=p.chromium.executable_path
        failures=[]
        with tempfile.TemporaryDirectory(prefix='agebloom-checks-') as where:
            for case in cases:
                print('Running',case.name,flush=True)
                env={**os.environ,'BLOOM_SHOTS':str(Path(where)/case.stem),'PYTHONUTF8':'1'}
                rc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--case',str(case)],
                                  cwd=root,env=env).returncode
                if rc:failures.append(case.name)
        print(len(cases),'test groups.',len(failures),'failed.',*failures)
        if not cases or failures:raise SystemExit(1)
