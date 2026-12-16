"""Deterministic analytics for a fictional Product Marketing Operations demo."""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def load(name):
    with (DATA / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pct(numerator, denominator):
    require(denominator > 0, 'Percentage denominator must be positive')
    return round(100 * numerator / denominator, 2)


def total(rows, field):
    return sum(int(r[field]) for r in rows)


def unique(rows, field):
    require(len(rows) == len({r[field] for r in rows}), f'Duplicate {field}')


def analyze():
    launches = load('product_launches.csv')
    enablement = load('sales_enablement_weekly.csv')
    docs = load('knowledge_base.csv')
    unique(launches, 'launch_id')
    unique(docs, 'doc_id')
    require(len(enablement) == len({(r['time'], r['region']) for r in enablement}), 'Duplicate region/week')
    for r in launches:
        require(r['delivered_as_planned'] in {'0', '1'}, 'Invalid launch status')
    for r in enablement:
        n = int(r['eligible_reps'])
        require(n > 0 and all(0 <= int(r[k]) <= n for k in ('active_reps', 'trained_reps')), 'Invalid rep counts')
        require(int(r['content_views']) >= 0, 'Invalid content views')
    for r in docs:
        days = int(r['days_since_review'])
        require(days >= 0 and int(r['is_current']) == int(days <= 90), 'Inconsistent review status')
        require(int(r['has_owner']) == int(bool(r['owner'].strip()) and r['owner'] != 'Unassigned'), 'Inconsistent ownership status')

    by_product = defaultdict(list)
    for r in launches:
        by_product[r['product']].append(r)
    weeks = defaultdict(list)
    for r in enablement:
        weeks[r['time']].append(r)
    dates = sorted(weeks)
    require(len(dates) >= 2, 'Need at least two reporting weeks')
    regions = {r['region'] for r in enablement}
    require(all({r['region'] for r in rows} == regions for rows in weeks.values()), 'Incomplete regional reporting week')
    latest = weeks[dates[-1]]
    trend = [{'date': d[:10], 'adoption_pct': pct(total(weeks[d], 'active_reps'), total(weeks[d], 'eligible_reps'))} for d in dates]
    overdue = [r for r in docs if int(r['days_since_review']) > 90]
    unassigned = [r for r in docs if r['has_owner'] == '0']
    action = [r for r in docs if int(r['days_since_review']) > 90 or r['has_owner'] == '0']
    delayed = [r for r in launches if r['delivered_as_planned'] == '0']
    return {
        'data_notice': 'Synthetic portfolio demonstration, not actual Grafana Labs data.',
        'reporting_week': dates[-1][:10],
        'knowledge_base_snapshot': '2026-12-15',
        'launches': {
            'total': len(launches), 'on_schedule': total(launches, 'delivered_as_planned'),
            'on_schedule_pct': pct(total(launches, 'delivered_as_planned'), len(launches)), 'target_pct': 90,
            'delayed_count': len(delayed), 'delayed_records': delayed,
            'by_product': {p: {'total': len(rows), 'on_schedule_pct': pct(total(rows, 'delivered_as_planned'), len(rows))} for p, rows in sorted(by_product.items())},
        },
        'enablement': {
            'eligible_reps': total(latest, 'eligible_reps'), 'active_reps': total(latest, 'active_reps'),
            'adoption_pct': trend[-1]['adoption_pct'], 'target_pct': 80,
            'change_since_first_week_pp': round(trend[-1]['adoption_pct'] - trend[0]['adoption_pct'], 2),
            'training_completion_pct': pct(total(latest, 'trained_reps'), total(latest, 'eligible_reps')),
            'content_views': total(latest, 'content_views'), 'weekly_trend': trend,
            'by_region': {r['region']: {'eligible_reps': int(r['eligible_reps']), 'active_reps': int(r['active_reps']), 'adoption_pct': pct(int(r['active_reps']), int(r['eligible_reps']))} for r in latest},
        },
        'knowledge_base': {
            'total': len(docs), 'freshness_pct': pct(total(docs, 'is_current'), len(docs)),
            'ownership_pct': pct(total(docs, 'has_owner'), len(docs)), 'target_pct': 90,
            'overdue_count': len(overdue), 'unassigned_count': len(unassigned),
            'both_issues_count': len({r['doc_id'] for r in overdue} & {r['doc_id'] for r in unassigned}),
            'unique_action_count': len(action),
            'action_records': sorted(action, key=lambda r: (r['has_owner'] != '0' or int(r['days_since_review']) <= 90, -int(r['days_since_review']))),
        },
    }


if __name__ == '__main__':
    metrics = analyze()
    output = ROOT / 'metrics.json'
    output.write_text(json.dumps(metrics, indent=2) + '\n', encoding='utf-8')
    l, e, k = (metrics[key] for key in ('launches', 'enablement', 'knowledge_base'))
    print('Data validation passed.')
    print(f"Launch success: {l['on_schedule_pct']:.1f}% | Delayed: {l['delayed_count']}")
    print(f"Collateral adoption: {e['adoption_pct']:.1f}% | Improvement: {e['change_since_first_week_pp']:+.1f} pp")
    print(f"Document freshness: {k['freshness_pct']:.1f}% | Ownership: {k['ownership_pct']:.1f}%")
    print(f"Unique documents requiring action: {k['unique_action_count']}")
    print(f'Wrote {output.name}')
