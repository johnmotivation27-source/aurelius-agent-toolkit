"""Compare paired, independently supplied evaluation scores. No model calls."""
import math
import re
from .core import InputError, HASH, digest

CASE_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
EPS=1e-9
# Keep report precision finer than the comparison tolerance.
REPORT_PRECISION=12


def numeric(x, lo, hi):
    return type(x) in (int,float) and lo<=x<=hi and math.isfinite(x)


def suite_id(suite):
    if not isinstance(suite,dict) or set(suite)!={'schema_version','cases'} or type(suite['schema_version']) is not int or suite['schema_version']!=1 or not isinstance(suite['cases'],list) or not 1<=len(suite['cases'])<=1000:
        raise InputError('Invalid evaluation suite schema.')
    ids=set()
    for c in suite['cases']:
        if not isinstance(c,dict) or set(c)!={'id','critical','weight','case_sha256'} or not isinstance(c['id'],str) or not CASE_ID.fullmatch(c['id']) or c['id'] in ids or not isinstance(c['case_sha256'],str) or not HASH.fullmatch(c['case_sha256']) or type(c['critical']) is not bool or not numeric(c['weight'],1e-6,1e6):
            raise InputError('Invalid or duplicate evaluation case.')
        ids.add(c['id'])
    return digest(suite)


def _scores(run,expected,ids):
    if not isinstance(run,dict) or set(run)!={'schema_version','suite_id','skill_sha256','scores'} or type(run['schema_version']) is not int or run['schema_version']!=1 or run['suite_id']!=expected or not isinstance(run['skill_sha256'],str) or not HASH.fullmatch(run['skill_sha256']) or not isinstance(run['scores'],dict) or set(run['scores'])!=ids or not all(numeric(v,0,1) for v in run['scores'].values()):
        raise InputError('Invalid scores, suite digest, skill digest or case coverage.')
    return run['scores']


def compare(suite,baseline,candidate):
    sid=suite_id(suite); cases=suite['cases']; ids={c['id'] for c in cases}
    a,b=_scores(baseline,sid,ids),_scores(candidate,sid,ids)
    if baseline['skill_sha256']==candidate['skill_sha256']: raise InputError('Cannot compare identical declared revisions.')
    weight=math.fsum(c['weight'] for c in cases)
    pa=math.fsum(c['weight']*a[c['id']] for c in cases)/weight
    pb=math.fsum(c['weight']*b[c['id']] for c in cases)/weight
    deltas={c['id']:b[c['id']]-a[c['id']] for c in cases}
    critical=sorted(c['id'] for c in cases if c['critical'] and deltas[c['id']] < -EPS)
    # A critical failure beats even an apparent aggregate improvement; small
    # samples cannot establish improvement. This is a gate, not statistics.
    verdict=('regressed' if critical else 'insufficient' if len(cases)<5 else 'improved' if pb-pa>EPS else 'regressed' if pb-pa < -EPS else 'unchanged')
    return {'schema_version':1,'suite_id':sid,'baseline':baseline['skill_sha256'],'candidate':candidate['skill_sha256'],'cases':len(cases),'baseline_mean':round(pa,REPORT_PRECISION),'candidate_mean':round(pb,REPORT_PRECISION),'delta':round(pb-pa,REPORT_PRECISION),'wins':sum(v>EPS for v in deltas.values()),'losses':sum(v < -EPS for v in deltas.values()),'ties':sum(abs(v)<=EPS for v in deltas.values()),'critical_regressions':critical,'verdict':verdict,'note':'Descriptive paired scores only; not a confidence interval or proof of generalization.'}
