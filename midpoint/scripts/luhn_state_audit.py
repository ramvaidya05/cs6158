"""Replay development cases and align observed weighted contributions by Luhn right-position."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'
TARGET = ROOT / 'java/target'

# Runs inside the candidate container. Record actual return values of weighted_value.
WORKER = """
import json, sys
payload = json.load(sys.stdin)
scope = {}
exec(compile(payload['source'], 'candidate', 'exec'), scope)
rows = []
for case in payload['cases']:
    trace = {}
    def observe(frame, event, value):
        if frame.f_code.co_filename == 'candidate' and frame.f_code.co_name == 'weighted_value' and event == 'return':
            trace[frame.f_locals['right_pos']] = value
    def run():
        try:
            return {'status':'ok', 'value':scope['run'](case['operation'], case['data'])}
        except ValueError:
            return {'status':'exception','type':'CheckDigitException'}
        except Exception as exc:
            return {'status':'exception','type':type(exc).__name__}
    plain = run()
    sys.setprofile(observe)
    try:
        traced = run()
    finally:
        sys.setprofile(None)
    assert plain == traced
    rows.append({'id':case['id'], 'result':plain, 'weights':trace})
print(json.dumps(rows))
"""


def command(args, stdin=None):
    return subprocess.run(args, input=stdin, text=True, capture_output=True, check=True, timeout=90)


def java_observations(cases, directory):
    cp = os.pathsep.join([str(TARGET/'classes'), (TARGET/'classpath.txt').read_text().strip()])
    source = (ROOT/'vendor/commons-validator/ModulusCheckDigit.java').read_text()
    original = 'total += weightedValue(charValue, leftPos, rightPos);'
    assert source.count(original) == 1
    instrumented = source.replace(original, '''int observed = weightedValue(charValue, leftPos, rightPos);
            System.err.println("W " + rightPos + " " + observed);
            total += observed;''')
    path = directory/'ModulusCheckDigit.java'
    path.write_text(instrumented)
    command(['javac', '-cp', cp, '-d', str(directory), str(path)])
    rows = {}
    for case in cases:
        args = ['java', '-cp', cp, 'lab.Harness', 'reference']
        data = json.dumps([case])
        plain = json.loads(command(args, data).stdout)[0]
        args[2] = str(directory) + os.pathsep + cp
        traced = command(args, data)
        assert json.loads(traced.stdout)[0] == plain
        del plain['id']
        weights = {}
        for line in traced.stderr.splitlines():
            if line.startswith('W '):
                _, pos, value = line.split()
                weights[pos] = int(value)
        rows[case['id']] = {'result':plain, 'weights':weights}
    return rows


def replay(source, cases):
    args = ['docker','run','--rm','-i','--network=none','--read-only','--cap-drop=ALL',
            '--security-opt=no-new-privileges','--memory=256m','--cpus=1','--pids-limit=64',
            '--entrypoint','python3','migration-lab-cpython:v1','-I','-c',WORKER]
    return json.loads(command(args, json.dumps({'source':source,'cases':cases})).stdout)


def main():
    pilot = next(EVIDENCE.glob('*-validator-luhn-pilot'))
    sources = [pilot/'candidate-0.py', *sorted(EVIDENCE.glob('*-validator-*/trial-*/initial/candidate.py'))]
    cases = json.loads((pilot/'frozen-suite.json').read_text())['cases']['visible']
    with tempfile.TemporaryDirectory() as tmp:
        java = java_observations(cases, Path(tmp))
    report = {'scope':'Initial model translations, development cases only, CPython traced', 'trials':[]}
    for path in sources:
        suite = next(p for p in path.parents if (p/'frozen-suite.json').exists())
        assert json.loads((suite/'frozen-suite.json').read_text())['cases']['visible'] == cases
        score_path = (pilot/'attempt-0' if path.parent == pilot else path.parent)/'visible/score.json'
        archived = json.loads(score_path.read_text())['cpython']
        failures = []
        rows = replay(path.read_text(), cases)
        assert [r['id'] for r in rows] == [c['id'] for c in cases]
        comparable = mismatches = 0
        for row in rows:
            expected = java[row['id']]
            shared = expected['weights'].keys() & row['weights'].keys()
            comparable += len(shared)
            differences = [p for p in shared if expected['weights'][p] != row['weights'][p]]
            mismatches += len(differences)
            passed = expected['result'] == row['result']
            assert passed == (row['id'] in archived['passed_ids'])
            if not passed:
                failures.append({'case':row['id'], 'java':expected,'python':row,'different_shared_positions':differences})
        report['trials'].append({'candidate':str(path.relative_to(ROOT)), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'cases':len(cases),'shared_contributions':comparable,'different_contributions':mismatches,'failures':failures})
    # Qualify alignment on identical inputs with opposite traversal orders and a planted arithmetic defect.
    controls = {}
    inputs = [c for c in cases if isinstance(c['data'],str) and c['data'].isascii() and c['data'].isdigit()]
    for order in ['forward','reverse','fault']:
        indices = 'reversed(range(len(data)))' if order == 'reverse' else 'range(len(data))'
        adjust = 'return value' if order == 'fault' else 'return value - 9 if value > 9 else value'
        source = f"""def weighted_value(digit, right_pos):
    value = digit * (2 if right_pos % 2 == 0 else 1)
    {adjust}
def run(operation, data):
    total = sum(weighted_value(int(data[i]), len(data)-i+(operation=='calculate')) for i in {indices})
    if total == 0 and operation=='calculate': raise ValueError()
    return str(-total % 10) if operation=='calculate' else bool(total and total % 10 == 0)
"""
        rows = replay(source,inputs)
        differences = sum(r['weights'] != java[r['id']]['weights'] for r in rows)
        if order != 'fault':
            assert differences == 0 and all(r['result']==java[r['id']]['result'] for r in rows)
        else:
            assert differences > 0
        controls[order] = {'cases':len(rows),'trace_disagreements':differences}
    report['controls'] = controls
    output = ROOT/'reports/luhn-state-audit.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
