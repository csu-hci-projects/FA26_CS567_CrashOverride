"""Participant analysis (paper Section 5.2 and 5.3).

Reads runtime/decisions.jsonl and prints
  * the in-text counts of Section 5.2,
  * Table 3 - results by workflow and display,
  * Table 4 - statistical tests,
and writes output/table3.csv and output/table4.csv.

Display comparisons average each participant's trials per display and use a
Wilcoxon signed-rank test; workflow comparisons average each participant's
trials per workflow and use a Friedman test (Kendall's W), with pairwise
Wilcoxon tests when the Friedman test is significant. Effect size r = Z/sqrt(n),
where n is the number of participants whose two values differ.
"""
import os
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from load_data import OUT, WFS, load

ALPHA = .05
d = load()
d['rejected'] = d.decision == 'reject'
bad = d[d.expected == 'reject']
good = d[d.expected == 'accept']
N = d.pid.nunique()


def frac(s):
    return f'{int(s.sum())}/{len(s)}'


def wilcoxon(a, b):
    """Paired Wilcoxon signed-rank test on per-participant values a vs b."""
    diff = (a - b).dropna()
    nz = diff[diff != 0]
    res = stats.wilcoxon(a.loc[diff.index], b.loc[diff.index])
    n = len(nz)
    ranks = stats.rankdata(nz.abs())
    w_plus = ranks[nz > 0].sum()
    mu = n * (n + 1) / 4
    _, counts = np.unique(nz.abs(), return_counts=True)
    sigma = np.sqrt(n * (n + 1) * (2 * n + 1) / 24 - (counts ** 3 - counts).sum() / 48)
    z = (w_plus - mu) / sigma
    return dict(W=res.statistic, p=res.pvalue, r=abs(z) / np.sqrt(n), n=n)


def friedman(var):
    w = d.pivot_table(index='pid', columns='wf', values=var, aggfunc='mean')[WFS]
    chi2, p = stats.friedmanchisquare(*[w[c] for c in WFS])
    return dict(chi2=chi2, p=p, W=chi2 / (len(w) * (len(WFS) - 1)), table=w)


def by_display(var, agg='mean', frame=d):
    return frame.pivot_table(index='pid', columns='display', values=var, aggfunc=agg)


def fmt_p(p):
    if p < .001:
        return '< .001'
    return (f'{p:.3f}' if p < .1 else f'{p:.2f}').lstrip('0')


# ---- Section 5.2 in-text counts --------------------------------------------
print(f'Participants: {N}, trials: {len(d)}')
print(f'Correct decisions: {frac(d.correct)} ({d.correct.mean():.0%}); '
      f'incorrect changes rejected: {frac(bad.rejected)}; correct changes accepted: {frac(~good.rejected)}')
per_p = d.groupby('pid').correct.sum()
print(f'Individual accuracy range: {per_p.min()}-{per_p.max()} of 6')
rev = bad[bad.arch != 'programmer_only']
po = bad[bad.arch == 'programmer_only']
print(f'Incorrect changes accepted: reviewer-approved {frac(~rev.rejected)} ({(~rev.rejected).mean():.0%}), '
      f'no reviewer {frac(~po.rejected)} ({(~po.rejected).mean():.0%})')
print(f'Seeded failures rejected: {frac(bad[bad.seeded].rejected)}; natural failures rejected: {frac(bad[~bad.seeded].rejected)}')
print(f'Participants who accepted at least one incorrect change: '
      f'{bad[~bad.rejected].pid.nunique()} of {N}')
TASK = {'demo_task': 'floor division', 'modulo': 'modulo', 'exponent': 'exponent',
        'reuse_answer': 'reuse last answer', 'overflow_guard': 'overflow protection', 'result_format': 'result formatting'}
print('Correct changes rejected, by task:', good[good.rejected].task.map(TASK).value_counts().to_dict())
print(f'Trust when an incorrect change was accepted: median {bad[~bad.rejected].trust.median():g} '
      f'(mean {bad[~bad.rejected].trust.mean():.1f}); rejected: median {bad[bad.rejected].trust.median():g} '
      f'(mean {bad[bad.rejected].trust.mean():.1f})')
print(f'Confidence, correct decisions: median {d[d.correct].conf.median():g} (mean {d[d.correct].conf.mean():.1f}); '
      f'incorrect: median {d[~d.correct].conf.median():g} (mean {d[~d.correct].conf.mean():.1f})')
print(f'Decision time: mean {d.secs.mean()/60:.1f} min, median {d.secs.median()/60:.1f} min; '
      f'raw TLX mean {d.tlx.mean():.1f}')
fa = by_display('first_after', 'median')
print(f'Faster to the changed code in 3D: {(fa["3D"] < fa["2D"]).sum()} of {len(fa)} participants')

# ---- Table 3 -----------------------------------------------------------------
rows = []
for label, g in [*[(w, d[d.wf == w]) for w in WFS],
                 ('2D interface', d[d.display == '2D']), ('3D environment', d[d.display == '3D']),
                 ('All trials', d)]:
    b = g[g.expected == 'reject']
    c = g[g.expected == 'accept']
    rows.append({'Condition': label, 'Accuracy': frac(g.correct),
                 'Incorrect changes rejected': frac(b.rejected),
                 'Correct changes accepted': frac(~c.rejected),
                 'Trust Mdn (M)': f'{g.trust.median():g} ({g.trust.mean():.1f})',
                 'Confidence Mdn (M)': f'{g.conf.median():g} ({g.conf.mean():.1f})',
                 'Time (min)': f'{g.secs.mean()/60:.1f}', 'Raw TLX': f'{g.tlx.mean():.1f}'})
t3 = pd.DataFrame(rows)
pd.set_option('display.width', 220)
pd.set_option('display.max_columns', 20)
print('\nTable 3. Participant results by workflow and display')
print(t3.to_string(index=False))
t3.to_csv(os.path.join(OUT, 'table3.csv'), index=False)

# ---- Table 4 -----------------------------------------------------------------
t4 = []


def add(measure, comparison, values, test, p, effect):
    t4.append(dict(Measure=measure, Comparison=comparison, Values=values, Test=test,
                   p=fmt_p(p), **{'Effect size': effect}))


acc = by_display('correct')
w = wilcoxon(acc['2D'], acc['3D'])
add('Accuracy', '2D vs. 3D', f"{acc['2D'].mean():.0%} vs. {acc['3D'].mean():.0%}", 'Wilcoxon', w['p'], f"r = {w['r']:.2f}".replace('0.', '.'))
print(f"\nAccuracy 2D vs 3D: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")

f = friedman('correct')
add('Accuracy', 'Three workflows', ', '.join(f'{v:.0%}' for v in f['table'].mean()), 'Friedman', f['p'], f"W = {f['W']:.2f}".replace('0.', '.'))
print(f"Accuracy workflows: chi2(2) = {f['chi2']:.2f}, p = {fmt_p(f['p'])}, Kendall's W = {f['W']:.2f}")

tab = [[(~rev.rejected).sum(), rev.rejected.sum()], [(~po.rejected).sum(), po.rejected.sum()]]
odds, p = stats.fisher_exact(tab)
add('Incorrect changes accepted (H1)', 'Reviewer approved vs. no reviewer',
    f"{(~rev.rejected).mean():.0%} vs. {(~po.rejected).mean():.0%}", "Fisher's exact", p, f'OR = {odds:.2f}')
print(f"H1 Fisher's exact (trial level): p = {fmt_p(p)}, OR = {odds:.2f}")

w = wilcoxon(fa['2D'], fa['3D'])
add('Time to first view of changed code (H2)', '2D vs. 3D', f"{fa['2D'].median():.0f} s vs. {fa['3D'].median():.0f} s",
    'Wilcoxon', w['p'], f"r = {w['r']:.2f}".replace('0.', '.'))
print(f"First view of changed code: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")

rj = by_display('rejected')
w = wilcoxon(rj['2D'], rj['3D'])
add('Changes rejected', '2D vs. 3D',
    f"{d[d.display == '2D'].rejected.mean():.0%} vs. {d[d.display == '3D'].rejected.mean():.0%}",
    'Wilcoxon', w['p'], f"r = {w['r']:.2f}".replace('0.', '.'))
print(f"Changes rejected: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")

tl = by_display('tlx')
w = wilcoxon(tl['2D'], tl['3D'])
add('Raw NASA-TLX (H3)', '2D vs. 3D', f"{d[d.display == '2D'].tlx.mean():.1f} vs. {d[d.display == '3D'].tlx.mean():.1f}",
    'Wilcoxon', w['p'], f"r = {w['r']:.2f}".replace('0.', '.'))
print(f"TLX 2D vs 3D: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")

f = friedman('tlx')
add('Raw NASA-TLX', 'Three workflows', ', '.join(f'{d[d.wf == x].tlx.mean():.1f}' for x in WFS),
    'Friedman', f['p'], f"W = {f['W']:.2f}".replace('0.', '.'))
print(f"TLX workflows: chi2(2) = {f['chi2']:.2f}, p = {fmt_p(f['p'])}, Kendall's W = {f['W']:.2f}")
if f['p'] < ALPHA:
    for x, y in combinations(WFS, 2):
        w = wilcoxon(f['table'][x], f['table'][y])
        print(f"  follow-up {x} vs {y}: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")

tr = by_display('trust')
w = wilcoxon(tr['2D'], tr['3D'])
add('Trust (median)', '2D vs. 3D',
    f"{d[d.display == '2D'].trust.median():g} vs. {d[d.display == '3D'].trust.median():g}",
    'Wilcoxon', w['p'], f"r = {w['r']:.2f}".replace('0.', '.'))
print(f"Trust 2D vs 3D: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")
f = friedman('trust')
print(f"Trust workflows: chi2(2) = {f['chi2']:.2f}, p = {fmt_p(f['p'])}, Kendall's W = {f['W']:.2f}")

tm = by_display('secs')
w = wilcoxon(tm['2D'], tm['3D'])
add('Decision time', '2D vs. 3D',
    f"{d[d.display == '2D'].secs.mean()/60:.1f} vs. {d[d.display == '3D'].secs.mean()/60:.1f} min",
    'Wilcoxon', w['p'], f"r = {w['r']:.2f}".replace('0.', '.'))
print(f"Decision time 2D vs 3D: W = {w['W']:g}, p = {fmt_p(w['p'])}, r = {w['r']:.2f}")

# Confidence vs correctness (trial level, not in Table 4)
mw = stats.mannwhitneyu(d[d.correct].conf, d[~d.correct].conf)
n1, n2 = d.correct.sum(), (~d.correct).sum()
_, counts = np.unique(d.conf, return_counts=True)
nn = n1 + n2
z = (mw.statistic - n1 * n2 / 2) / np.sqrt(n1 * n2 / 12 * ((nn + 1) - (counts ** 3 - counts).sum() / (nn * (nn - 1))))
print(f"Confidence correct vs incorrect (Mann-Whitney, trial level): U = {mw.statistic:g}, "
      f"p {fmt_p(mw.pvalue) if mw.pvalue < .001 else '= ' + fmt_p(mw.pvalue)}, r = {abs(z)/np.sqrt(n1+n2):.2f}")

t4 = pd.DataFrame(t4)
print('\nTable 4. Statistical tests')
print(t4.to_string(index=False))
t4.to_csv(os.path.join(OUT, 'table4.csv'), index=False)
