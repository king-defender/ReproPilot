import subprocess, sys, json
def check(args, expected):
    code=subprocess.run([sys.executable,'repro.py',*args]).returncode
    if code!=expected:
        raise RuntimeError((args,code,expected))
check([],0)
data=json.load(open('report/result.json'))
assert data['reduced']==['#offers'] and data['broken']['overflow']==125
for fixed in (False,True):
    check(['report/regression.json','--check']+(['--fixed'] if fixed else []),0 if fixed else 10)
print('PASS: regression failed before repair and passed after repair')

subprocess.run([sys.executable, 'render_report.py'], check=True)
subprocess.run([sys.executable, '-m', 'unittest', 'test_report'], check=True)

# Keep the default shop report intact. Exercise the second case in isolation.
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

with TemporaryDirectory() as folder:
    root = Path(folder)
    for name in ('planner.json', 'planner.html', 'record.py', 'repro.py', 'render_report.py'):
        copyfile(name, root / name)

    def replay(*args, expected=0):
        result = subprocess.run([sys.executable, 'repro.py', *args], cwd=root)
        if result.returncode != expected:
            raise RuntimeError((args, result.returncode, expected))

    subprocess.run([sys.executable, 'record.py', 'planner.json', '--demo'], cwd=root, check=True)
    assert json.loads((root / 'report/demo.json').read_text()) == json.loads((root / 'planner.json').read_text())
    replay('report/demo.json')
    result = json.loads((root / 'report/result.json').read_text())
    assert result['reduced'] == ['#teams', '#next']
    assert result['broken']['overflow'] == 84
    assert result['direct'] == result['repaired']
    subprocess.run([sys.executable, 'render_report.py'], cwd=root, check=True)
    regression = 'report/regression.json'
    for _ in range(2):
        replay(regression, '--check', expected=10)
        replay(regression, '--check', '--fixed')

    case = json.loads((root / regression).read_text())
    # Opening Teams alone also overflows, but shows the wrong week.
    case['actions'] = ['#teams']
    (root / 'control.json').write_text(json.dumps(case))
    replay('control.json', '--check', expected=2)
    # Selecting next week without opening Teams fits the viewport.
    case['actions'] = ['#next']
    (root / 'control.json').write_text(json.dumps(case))
    replay('control.json', '--check')
    print('PASS: planner reduction, repeat replay, wrong week and fitting controls')
