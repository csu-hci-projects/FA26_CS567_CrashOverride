"""Shared paths and loaders for the analysis scripts.

Paths are resolved from this file's location, so the scripts can be run from
any working directory inside or outside the repository.
"""
import glob
import json
import os

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# Participant decision log (one JSON object per trial). Override with the
# CRASHOVERRIDE_DECISIONS environment variable to point at another copy.
P = os.environ.get('CRASHOVERRIDE_DECISIONS', os.path.join(ROOT, 'runtime', 'decisions.jsonl'))
# Cached agent outputs. response_01..18 are the 18 generated changes (6 tasks x
# 3 workflows) evaluated in Section 5.1; response_19..24 are the seeded-failure
# versions shown to participants and are not part of the system evaluation.
CACHE = os.path.join(ROOT, 'runtime', 'cache')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
os.makedirs(OUT, exist_ok=True)

WF = {'programmer_only': 'Programmer only',
      'programmer_reviewer': 'Programmer + Reviewer',
      'planner_programmer_reviewer': 'Planner + Prog. + Reviewer'}
WFS = list(WF.values())
TLX = ['mental', 'physical', 'temporal', 'performance', 'effort', 'frustration']


def first_view(inter, targets):
    ts = [e['t'] for e in (inter or []) if e.get('type') == 'view' and e.get('target') in targets]
    return min(ts) if ts else None


def load():
    """Participant trials as a DataFrame (one row per decision)."""
    if not os.path.exists(P):
        raise SystemExit(f'Decision log not found: {P}\n'
                         'Place decisions.jsonl in runtime/ or set CRASHOVERRIDE_DECISIONS.')
    rows = []
    with open(P, encoding='utf-8') as fh:
        for l in fh:
            if not l.strip():
                continue
            r = json.loads(l)
            w = r['questionnaire']['workload']
            rows.append(dict(
                pid=r['participant_id'], trial=r['trial_id'], ts=r['timestamp'], task=r['task_id'],
                wf=WF[r['architecture']], arch=r['architecture'],
                display='2D' if r['display'] == '2d' else '3D',
                decision=r['decision'], expected=r['expected_decision'], correct=bool(r['correct']),
                secs=r['decision_seconds'], trust=r['responses']['trust'], conf=r['responses']['confidence'],
                tlx=sum(w[k] for k in TLX) / 6,
                first_after=first_view(r.get('interactions'), {'after'}),
                first_review=first_view(r.get('interactions'), {'review', 'reviewer', 'feedback'}),
                seeded=r['task_id'] in ('modulo', 'overflow_guard')))
    return pd.DataFrame(rows)


def load_agents():
    """The 18 generated changes (response_01..18) as a DataFrame."""
    rows = []
    for i in range(1, 19):
        f = os.path.join(CACHE, f'response_{i:02d}.json')
        d = json.load(open(f, encoding='utf-8'))
        m = d['metadata']
        ev = m['evaluation']
        row = dict(cache_id=d['cache_id'], task=d['task']['id'], arch=d['architecture'],
                   wf=WF[d['architecture']], model_calls=m['model_calls'],
                   input_tokens=m['input_tokens'], output_tokens=m['output_tokens'],
                   total_tokens=m['input_tokens'] + m['output_tokens'],
                   elapsed_s=m['elapsed_seconds'], hidden_pass=ev['hidden_pass_rate'],
                   regressions=len(ev.get('regressions') or []),
                   correct_decision=ev['correct_decision'])
        for a in d['agents']:
            resp = a.get('response') or {}
            row[f"{a['role']}_tokens"] = resp.get('input_tokens', 0) + resp.get('output_tokens', 0)
            if a['role'] == 'reviewer':
                row['verdict'] = a['data'].get('verdict')
                row['issues'] = len(a['data'].get('issues') or [])
            if a['role'] == 'planner':
                row['plan_steps'] = len(a['data'].get('steps') or [])
                row['edge_cases'] = len(a['data'].get('edge_cases') or [])
        rows.append(row)
    return pd.DataFrame(rows)
