"""Operator-only ordinal scoring and paired comparisons. Standard library only."""
from pathlib import Path
from math import floor
from sys import float_info
import json

ROOT = Path(__file__).resolve().parent
LIMIT = 100_000

def require(condition):
    if not condition:
        raise ValueError("validation failed")

def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d)
        d[k] = v
    return d

def reject(_):
    raise ValueError("invalid numeric literal")

def read(p, size=4*1024*1024):
    p = Path(p)
    require(p.is_file() and not p.is_symlink())
    with p.open('rb') as f:
        b = f.read(size + 1)
    require(len(b) <= size)
    return json.loads(b.decode('utf-8'), object_pairs_hook=unique, parse_constant=reject)

def validate(group, ids, k, *, full=False):
    require(type(k) is int and 2 <= k <= 100)
    require(type(group) is dict and 0 < len(group) <= LIMIT)
    require(0 < len(ids) <= LIMIT and len(set(ids)) == len(ids))
    require(all(type(i) is str and 0 < len(i) <= 200 for i in ids))
    require(set(group) <= set(ids) and (not full or set(group) == set(ids)))
    require(all(type(v) is int and 0 <= v < k for v in group.values()))
    return group

def load_map(path, ids, k, *, full=False):
    d = read(path)
    require(type(d) is dict and set(d)=={'predictions'})
    return validate(d['predictions'], ids, k, full=full)

def r4(x):
    # JS Math.round((x + Number.EPSILON) * 1e4) / 1e4
    v=(x+float_info.epsilon)*10000
    return (floor(v) + int(v - floor(v) >= 0.5))/10000

def ratio(x,n):
    return r4(x/n) if n else 0.0

def score(truth, pred, k=5, threshold=2):
    """Compute all five OCI GRADING statistics. Illegal IDs fail before scoring."""
    validate(truth,truth.keys(),k,full=True)
    validate(pred,truth.keys(),k)
    require(type(threshold) is int and 0<threshold<k)
    n=len(pred)
    matrix=[[0]*k for _ in range(k)]
    for key,v in pred.items():
        matrix[truth[key]][v] += 1
    rows = list(map(sum,matrix))
    cols = list(map(sum,zip(*matrix)))
    obs=exp=0.0
    tp=tn=correct=0
    for i in range(k):
        for j in range(k):
            w=(i-j)**2/(k-1)**2
            obs += w*matrix[i][j]
            exp += w*((rows[i]*cols[j])/n)
            if i==j: correct+=matrix[i][j]
            if i>=threshold and j>=threshold: tp+=matrix[i][j]
            if i<threshold and j<threshold: tn+=matrix[i][j]
    return {'qwk':r4(1-obs/exp if exp else 1), 'accuracy':ratio(correct,n),
            'referableSensitivity':ratio(tp,sum(rows[threshold:])),
            'referableSpecificity':ratio(tn,sum(rows[:threshold])),
            'coverage':ratio(n,len(truth))}
