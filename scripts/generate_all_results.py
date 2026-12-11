"""Reproduce every table, figure and statistic in the paper's Results section.

    python scripts/generate_all_results.py

Outputs are printed and written to scripts/output/.
"""
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
for name in ['agent_metrics.py', 'participant_stats.py', 'participant_figures.py']:
    print(f"\n{'=' * 20} {name} {'=' * 20}")
    runpy.run_path(os.path.join(HERE, name), run_name='__main__')
