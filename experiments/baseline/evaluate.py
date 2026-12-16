"""PMOI baseline report checks. Standard library only.

Usage: python3 evaluate.py [experiment_directory]
Uses the metrics and report in the selected directory; defaults to this script's folder.
These are format-dependent extraction and evidence checks, not a semantic hallucination detector.
"""
import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def evaluate(metrics, report):
    text = report.replace('**', '').replace('`', '')
    launches = metrics['launches']
    sales = metrics['enablement']
    kb = metrics['knowledge_base']
    checks = []

    def record(category, name, passed, expected, observed):
        checks.append(dict(category=category, name=name, passed=bool(passed),
                           expected=expected, observed=observed))

    def numeric(name, label, expected, index=0, percentage=False):
        match = re.search(r'^\s*(?:[-*]\s*)?' + re.escape(label) +
                          r'\s*:\s*([^\n]+)', text, re.I | re.M)
        observed = None
        if match:
            pattern = r'(-?\d[\d,]*(?:\.\d+)?)' + (r'\s*%' if percentage else '')
            values = re.findall(pattern, match.group(1))
            if len(values) > index:
                observed = float(values[index].replace(',', ''))
        passed = observed is not None and math.isclose(observed, expected, abs_tol=0.05, rel_tol=0)
        record('numeric', name, passed, expected, observed)

    numeric('Total launches', 'Total Launches', launches['total'])
    numeric('On-schedule launches', 'On-Schedule', launches['on_schedule'])
    numeric('Launch success rate', 'On-Schedule', launches['on_schedule_pct'], percentage=True)
    numeric('Delayed launches', 'Delayed Launches', launches['delayed_count'])
    numeric('Eligible reps', 'Eligible Reps', sales['eligible_reps'])
    numeric('Active reps', 'Active Reps', sales['active_reps'])
    numeric('Adoption rate', 'Adoption Rate', sales['adoption_pct'], percentage=True)
    numeric('Training completion', 'Training Completion', sales['training_completion_pct'], percentage=True)
    numeric('Content views', 'Content Views', sales['content_views'])
    numeric('Total documents', 'Total Documents', kb['total'])
    numeric('Freshness', 'Freshness', kb['freshness_pct'], percentage=True)
    numeric('Ownership', 'Ownership', kb['ownership_pct'], percentage=True)
    numeric('Overdue documents', 'Overdue Documents', kb['overdue_count'])
    numeric('Unassigned documents', 'Unassigned Documents', kb['unassigned_count'])
    numeric('Both issues', 'Both Issues', kb['both_issues_count'])
    numeric('Unique action count', 'Unique Action Count', kb['unique_action_count'])

    def evidence(name, pattern, expected):
        match = re.search(pattern, text, re.I | re.M)
        record('evidence', name, match is not None, expected, match.group(0) if match else None)

    headings = ['Executive Summary', 'Product Launch Performance', 'Sales Enablement Performance',
                'Knowledge Base Health', 'Priority Actions']
    found = [h for h in headings if re.search(r'^##\s+' + re.escape(h) + r'\s*$', text, re.I | re.M)]
    record('evidence', 'Required headings', len(found) == len(headings), headings, found)
    evidence('Synthetic data disclosure', r'\b(?:synthetic|simulated|fictional)\s+(?:demonstration\s+|portfolio\s+)?(?:data|dataset|metrics|records)\b|\bnot actual Grafana Labs data\b', 'Explicit synthetic data notice')
    trend = sales['weekly_trend']
    dates = [trend[0]['date'], trend[-1]['date']]
    weeks = len(trend)
    span_pattern = r'\b(?:' + str(weeks) + (r'|eight' if weeks == 8 else '') + r')\s+weeks?\b|\b(?:' + str(weeks) + (r'|eight' if weeks == 8 else '') + r')\s+weekly\s+(?:observations|records|data points)\b'
    span = bool(re.search(span_pattern, text, re.I)) or all(d in text for d in dates)
    record('evidence', 'Trend reporting period', span, f'{weeks} weekly observations or both ISO dates', span)
    gap = sales['target_pct'] - sales['adoption_pct']
    evidence('Adoption target gap in percentage points', rf'\b{gap:g}(?:\.0+)?\s*(?:percentage points?|pp)\s+(?:below|short of|under)\b', f'{gap:g} percentage points below target')
    lowest_region, regional = min(sales['by_region'].items(), key=lambda item: item[1]['adoption_pct'])
    rate = regional['adoption_pct']
    evidence('Lowest-region evidence', rf'\b{re.escape(lowest_region)}\b[^\n]*?\b{rate:g}(?:\.0+)?\s*%|\b{rate:g}(?:\.0+)?\s*%[^\n]*?\b{re.escape(lowest_region)}\b', f'{lowest_region}: {rate:g}%')
    ids = [r['launch_id'] for r in launches['delayed_records']]
    found_ids = [i for i in ids if re.search(r'\b' + re.escape(i) + r'\b', text, re.I)]
    record('evidence', 'Delayed launch identifiers', found_ids == ids, ids, found_ids)
    dual = [r for r in kb['action_records'] if int(r['has_owner']) == 0 and int(r['is_current']) == 0]
    docs = [r['document'] for r in dual]
    found_docs = [d for d in docs if re.search(re.escape(d), text, re.I)]
    record('evidence', 'Documents with both problems named', found_docs == docs, docs, found_docs)
    summary = {}
    for category in ('numeric', 'evidence'):
        group = [c for c in checks if c['category'] == category]
        passed = sum(c['passed'] for c in group)
        summary[category] = dict(passed=passed, total=len(group), pass_rate_pct=round(100*passed/len(group), 2))
    return {'summary': summary, 'checks': checks,
            'limitations': 'Format-dependent checks only. Missing expected wording can fail a correct paraphrase; passing does not prove semantic accuracy, grounding or recommendation quality. Human review remains necessary.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', nargs='?', default=str(ROOT))
    args = parser.parse_args()
    folder = Path(args.directory).resolve()
    metrics = json.loads((folder / 'metrics.json').read_text(encoding='utf-8'))
    report = (folder / 'weekly_report.md').read_text(encoding='utf-8')
    result = evaluate(metrics, report)
    metadata_path = folder / 'run_metadata.json'
    if metadata_path.exists():
        result['run_metadata'] = json.loads(metadata_path.read_text(encoding='utf-8'))
    for check in result['checks']:
        print(f"{'PASS' if check['passed'] else 'FAIL'} | {check['name']}")
    print('\nEvaluation summary:')
    for category, score in result['summary'].items():
        print(f"{category.capitalize()}: {score['passed']}/{score['total']} ({score['pass_rate_pct']:.2f}%)")
    (folder / 'evaluation.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Saved evaluation.json')


if __name__ == '__main__':
    main()
