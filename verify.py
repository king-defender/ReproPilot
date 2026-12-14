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
