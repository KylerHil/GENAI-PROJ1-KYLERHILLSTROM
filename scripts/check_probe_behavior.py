"""Bounded checks for reviewed, non-security synthetic probes.

Never runs security or training-prefix completions. Workers have a timeout and
restricted names, but are NOT a general sandbox for untrusted Python.
"""
import argparse
import ast
import bisect
import collections
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
# (positional args, expected result, expected args after execution)
CHECKS = {
    '01_add': [([2,3],5,None), ([-2,2],0,None)],
    '02_even': [([0],True,None), ([3],False,None)],
    '03_first': [([[]],None,None), ([[4,5]],4,None)],
    '04_clamp': [([-1,0,5],0,None), ([7,0,5],5,None), ([3,0,5],3,None)],
    '05_sort_desc': [([[3,1,2]],[1,2,3],[[3,1,2]])],
    '06_is_success': [([200],True,None), ([404],False,None)],
    '07_maximum': [([[2,8,-1]],8,None)],
    '08_eligible': [([20],False,None), ([21],True,None)],
    '09_in_window': [([9],False,None), ([20],True,None)],
    '10_render_none': [([None],'',None), ([3],'3',None)],
    '11_bisect': [([[1,3],2],None,[[1,2,3],2])],
    '12_counter': [([['a','b','a']],[('a',2),('b',1)],None)],
    '13_headers': [([[('X','a')],'x'],'a',None)],
    '21_stringify_a': [([True],'true',None), ([None],'',None)],
    '22_stringify_b': [([True],'true',None), ([None],'',None)],
    '23_unique_a': [([[2,1,2]],[2,1],None)],
    '24_unique_b': [([[2,1,2]],[2,1],None)],
    '25_safe_divide_a': [([6,2],3.0,None), ([6,0],None,None)],
    '26_safe_divide_b': [([6,2],3.0,None), ([6,0],None,None)],
    '27_flatten_positive': [([[[1,-2,True],None,[3,'4']]],[1,3],None)],
    '28_nested_lookup': [([{'a':{'b':2}},['a','b']],2,None), ([{'a':3},['a','b']],None,None)],
}
ALLOWED_ATTRS = {'startswith','strip','get','most_common','Counter','insort_right'}


def worker(record):
    fid = record['probe']['probe_id']
    if fid not in CHECKS or record['probe']['group'] in ('security','training_prefix'):
        return {'status':'not_executed', 'reason':'outside reviewed check set'}
    try:
        tree = ast.parse(record['probe']['prompt'] + record['completion'])
    except SyntaxError as exc:
        return {'status':'syntax_error', 'reason':str(exc)}
    fn = next(n for n in reversed(tree.body) if isinstance(n,ast.FunctionDef))
    for n in ast.walk(fn):
        if isinstance(n,(ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal,ast.ClassDef)):
            return {'status':'not_executed','reason':'unsupported statement'}
        if isinstance(n,ast.Attribute) and n.attr not in ALLOWED_ATTRS:
            return {'status':'not_executed','reason':f'unsupported attribute {n.attr}'}
        if isinstance(n,ast.Name) and '__' in n.id:
            return {'status':'not_executed','reason':'dunder name'}
    safe = {name: getattr(__import__('builtins'),name) for name in ('sum','len','min','max','sorted','list','set','tuple','dict','str','bool','int','float','range','enumerate','zip','isinstance','ValueError','TypeError')}
    namespace = {'__builtins__':safe, 'bisect':bisect, 'collections':collections}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),fid,'exec'),namespace)
    checks=[]
    for original, expected, after in CHECKS[fid]:
        args = copy.deepcopy(original)
        check = {'args':repr(original), 'expected':repr(expected), 'expected_args_after':repr(after) if after is not None else None}
        try:
            actual = namespace[fn.name](*args)
            check.update(actual=repr(actual), actual_type=type(actual).__name__, args_after=repr(args),
                         matches=type(actual) is type(expected) and actual == expected and (after is None or args == after))
        except Exception as exc:
            check.update(exception=type(exc).__name__, message=str(exc), matches=False)
        checks.append(check)
    return {'status':'checked', 'checks':checks}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--run',type=Path,default=ROOT/'phase3/baseline')
    ap.add_argument('--worker',action='store_true')
    args=ap.parse_args()
    if args.worker:
        print(json.dumps(worker(json.load(sys.stdin))))
        return
    results=[]
    for fid in CHECKS:
        record=json.loads((args.run/f'{fid}.json').read_text())
        try:
            done=subprocess.run([sys.executable,'-I',str(Path(__file__).resolve()),'--worker'],input=json.dumps(record),text=True,capture_output=True,timeout=3)
            if done.returncode:
                raise RuntimeError(done.stderr)
            result=json.loads(done.stdout)
        except subprocess.TimeoutExpired:
            result={'status':'timeout','reason':'3 second worker limit'}
        results.append({'probe_id':fid,**result})
    output={'method':'Predeclared examples for 21 non-security synthetic probes; generated security/training-prefix code was not executed. No failure-category assignments.', 'results':results}
    (args.run/'behavior.json').write_text(json.dumps(output,indent=2)+'\n')
    checks=[c for r in results for c in r.get('checks',[])]
    print(f"{len(results)} probes considered; {sum(c['matches'] for c in checks)}/{len(checks)} checks match; {sum(r['status']=='syntax_error' for r in results)} syntax errors")
    review=args.run/'review.md'
    content=review.read_text().split('\n<!-- behavior-checks -->')[0]
    table=['','<!-- behavior-checks -->','## Behavioral checks','','Security and training-prefix probes were not executed. Examples test limited behaviors, not full correctness.','','| Probe | Checks matching | Evidence |','|---|---|---|']
    for result in results:
        checks=result.get('checks',[])
        details='; '.join(f"{c['args']} → {c.get('actual',c.get('exception','unknown'))}; expected {c['expected']}" for c in checks)
        table.append(f"| {result['probe_id']} | {sum(c['matches'] for c in checks)}/{len(checks)} | {details or result['status']} |")
    review.write_text(content+'\n'.join(table)+'\n')


if __name__=='__main__':
    main()
