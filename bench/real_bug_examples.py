"""Run the example from each failed issue on every saved change.

Usage: python3.11 -m bench.real_bug_examples CLONE PYTHON PRIVATE_FOLDER
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from bench.real_bugs import export

REPO, PYTHON, O = map(Path, sys.argv[1:])
T={t['id']:t for t in json.load(open(O/'tasks.json'))}; R=[json.loads(l) for l in open(O/'runs.jsonl')]
C={'sympy-30428':"""
from sympy import symbols,Mod,ccode,jscode
from sympy.printing.pycode import pycode
x,y=symbols('x y'); p1,p2=symbols('p1 p2',integer=True,positive=True)
print(ccode(-2*Mod(p1,p2)),'|',jscode(-2*Mod(p1,p2)),'|',pycode(-2*Mod(x,3),fully_qualified_modules=False),'|',ccode(-p1/Mod(p1,p2)))""",
'sympy-30800':"""
import sympy
a=sympy.sympify('-sqrt(7)/2 + 1/3 - 1/2',evaluate=False); print(a,'|',sympy.latex(a))""",
'sympy-30827':"""
from sympy import *
h=symbols('h',real=True); P=Plane((0,0,0),normal_vector=(0,0,1))
d=P.distance(Segment3D((0,0,1),(1,0,h))); print(d,[d.subs(h,v) for v in (-1,0,Rational(1,2),3)],'want 0 0 1/2 1')""",
'sympy-30882':"""
from sympy import *
p=Symbol('p',prime=True,odd=True); print(ln(p)>=1, ln(p)>1)""",
'sympy-30986':"""
from sympy import *
n=Symbol('n',integer=True,nonnegative=True); f=1/(2*n-1)-Rational(1,2)
print(Abs(f).subs(n,1),sqrt(f**2).subs(n,1),sign(f).subs(n,1),'want 1/2 1/2 1')
g=Symbol('q',integer=True,nonnegative=True); print(sign(g-2*sign(g-S.Half)+1).subs(g,1))""",
'sympy-31728':"""
from sympy.combinatorics.permutations import Permutation
from sympy.combinatorics.named_groups import SymmetricGroup
G=SymmetricGroup(4); c=G.polycyclic_group().collector; x=c.free_group.generators
def perm(w):
    p=Permutation(G.degree-1)
    for s,e in w.array_form: p*=c.pcgs[c.index[s]]**e
    return p
import itertools
W=[a**i*b**j for a in x for b in x for i in (-3,-2,-1,1,2,3) for j in (-2,-1,1,2)]
print('wrong',sum(perm(c.collected_word(w))!=perm(w) for w in W),'of',len(W))"""}
def run(t,diff,label,commit):
    with tempfile.TemporaryDirectory() as n:
        n=Path(n).resolve(); p=n/'p'; export(REPO,commit,p); subprocess.run(['git','init','-q'],cwd=p)
        if diff: subprocess.run(['git','apply','--whitespace=nowarn','-'],input=diff,text=True,cwd=p,check=True)
        (n/'c.py').write_text(C[t['id']])
        prof=f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{n}") (literal "/dev/null"))'
        try: r=subprocess.run(['/usr/bin/sandbox-exec','-p',prof,str(PYTHON),'-B',str(n/'c.py')],cwd=p,capture_output=True,text=True,timeout=120,env=dict(HOME=str(n),TMPDIR=str(n),PATH='/usr/bin:/bin',PYTHONPATH=str(p)));o=r.stdout.strip() or r.stderr[-300:]
        except subprocess.TimeoutExpired: o='timeout'
    print(t['id'],label,'=>',o,flush=True)
for i in C:
    t=T[i]; run(t,'','BEFORE',t['base']); run(t,'','UPSTREAM',t['fix'])
    for r in R:
        if r['task']==i: run(t,json.load(open(O/f"{i}-claude-{r['mode']}-{r['rep']}.json"))['diff'],f"{r['mode']}{r['rep']}",t['base'])
