"""Run the release checks locally from the project root in a clean copy."""
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copy2
import subprocess
import sys

def main():
    if not __debug__ or sys.flags.optimize:
        raise SystemExit('Run without Python optimization so assertions stay active.')
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for pattern in ('*.py','*.html','*.json'):
            for item in Path('.').glob(pattern):
                copy2(item, root / item.name)
        def check(*args, expected=0):
            result = subprocess.run([sys.executable, *args], cwd=root)
            if result.returncode != expected:
                raise RuntimeError((args, result.returncode, expected))
            print('PASS', *args, 'exit', expected, flush=True)
        for script in ('test.py', 'verify.py', 'check_tabs.py'):
            check(script)
        check('repro.py','tabs.json')
        check('repro.py','report/regression.json','--check',expected=10)
        check('repro.py','report/regression.json','--check','--fixed')
        check('render_report.py')

if __name__ == '__main__':
    main()
