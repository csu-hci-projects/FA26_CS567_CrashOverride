"""System evaluation of the generated changes (paper Section 5.1).

Reads runtime/cache/response_01..18.json and produces
  * Table 1  - hidden-test pass rate per task and workflow
  * Table 2  - generation cost per trial by workflow
  * Figure 2 - output/fig_agent_cost.png (mean tokens by agent role, median generation time)
  * output/agent_metrics.csv - one row per generated change
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from load_data import OUT, WFS, load_agents

TASKS = [('demo_task', 'Floor division'), ('modulo', 'Modulo'), ('exponent', 'Exponent'),
         ('reuse_answer', 'Reuse last answer'), ('overflow_guard', 'Overflow protection'),
         ('result_format', 'Result formatting')]

a = load_agents()
a.to_csv(os.path.join(OUT, 'agent_metrics.csv'), index=False)

# ---- Table 1 ----------------------------------------------------------------
print('Table 1. Hidden-test pass rate (R = correct participant decision is reject)')
print(f"{'Task':22s}" + ''.join(f'{w:>30s}' for w in WFS))
for key, name in TASKS:
    cells = []
    for w in WFS:
        r = a[(a.task == key) & (a.wf == w)].iloc[0]
        cells.append(f"{r.hidden_pass:.0%}" + (' R' if r.correct_decision == 'reject' else ''))
    print(f'{name:22s}' + ''.join(f'{c:>30s}' for c in cells))
print(f"{'Correct changes':22s}" + ''.join(
    f"{(a[a.wf == w].correct_decision == 'accept').sum()}/{(a.wf == w).sum():<0}".rjust(30) for w in WFS))
print('Changes with a regression:', a[a.regressions > 0][['cache_id', 'task', 'wf']].to_dict('records'))

# ---- Table 2 ----------------------------------------------------------------
print('\nTable 2. Generation cost per trial by workflow')
g = a.groupby('wf')
for w in WFS:
    s = a[a.wf == w]
    appr = 'n/a' if s.verdict.isna().all() else f"{(s.verdict == 'approve').sum()}/{len(s)}"
    print(f'{w:28s} calls={s.model_calls.iloc[0]}  tokens mean (SD) = {s.total_tokens.mean():,.0f} '
          f'({s.total_tokens.std():.0f})  median time = {s.elapsed_s.median():.1f} s  reviewer approvals = {appr}')
base = a[a.wf == WFS[0]].total_tokens.mean()
print('Token ratio vs Programmer only:', [float(round(a[a.wf == w].total_tokens.mean() / base, 1)) for w in WFS])
print('Total tokens, 18 trials:', f'{a.total_tokens.sum():,}')
rv = a[a.verdict.notna()]
print('Reviewer: approved', (rv.verdict == 'approve').sum(), 'of', len(rv),
      '| reviews listing issues:', rv[rv.issues > 0][['task', 'wf', 'issues']].to_dict('records'))
pl = a[a.plan_steps.notna()] if 'plan_steps' in a else a.iloc[0:0]
print('Planner: steps', int(pl.plan_steps.min()), '-', int(pl.plan_steps.max()),
      '| edge cases', int(pl.edge_cases.min()), '-', int(pl.edge_cases.max()))

# ---- Figure 2 ---------------------------------------------------------------
BLUE, ORANGE, GREEN = '#2e75d6', '#ed6c35', '#21ad7d'
LBL = ['Programmer only', 'Programmer +\nReviewer', 'Planner + Programmer +\nReviewer']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
                     'axes.spines.top': False, 'axes.spines.right': False})
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.3, 2.75))
x = np.arange(3)
bottom = np.zeros(3)
for col, color, name in [('programmer_tokens', BLUE, 'Programmer tokens (mean)'),
                         ('reviewer_tokens', ORANGE, 'Reviewer tokens (mean)'),
                         ('planner_tokens', GREEN, 'Planner tokens (mean)')]:
    vals = np.array([g.get_group(w)[col].fillna(0).mean() if col in a else 0 for w in WFS])
    ax1.bar(x, vals, 0.6, bottom=bottom, color=color, label=name)
    bottom += vals
ax1.set_title('Tokens per trial by agent role (mean)', fontweight='bold')
ax1.set_ylabel('Tokens per trial', fontweight='bold')
ax1.set_ylim(0, 5000); ax1.set_yticks(range(0, 5001, 500))
ax1.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter('{x:,.0f}'))
ax1.legend(loc='upper center', bbox_to_anchor=(0.5, -0.25), ncol=3, frameon=False)
ax2.bar(x, [g.get_group(w).elapsed_s.median() for w in WFS], 0.6, color=BLUE)
ax2.set_title('Median generation time per trial', fontweight='bold')
ax2.set_ylabel('Seconds', fontweight='bold')
ax2.set_ylim(0, 12); ax2.set_yticks(np.arange(0, 12.1, 2))
ax2.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter('{x:.1f}'))
for ax in (ax1, ax2):
    ax.set_xticks(x); ax.set_xticklabels(LBL)
    ax.yaxis.grid(True, color='black', lw=0.6); ax.set_axisbelow(True)
    ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'fig_agent_cost.png'), dpi=200)
print('\nSaved', os.path.join(OUT, 'fig_agent_cost.png'))
