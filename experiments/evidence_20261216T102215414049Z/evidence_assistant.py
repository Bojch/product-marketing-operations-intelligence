"""PMOI experiment 004: evidence-enriched structured output, unchanged factual checks.
Run from the project with: python3 evidence_assistant.py
Offline validation tests: python3 evidence_assistant.py --self-test
No external Python packages or API keys are needed.
"""
import argparse
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
MODEL = 'qwen3:1.7b'
URL = 'http://localhost:11434/api/chat'

# The schema constrains format, not the correct answers.
SCHEMA = {
    'type': 'object',
    'properties': {
        'adoption_gap_pp': {'type': 'number'},
        'trend_start': {'type': 'string'},
        'trend_end': {'type': 'string'},
        'trend_change_pp': {'type': 'number'},
        'lowest_region': {'type': 'string'},
        'lowest_region_adoption_pct': {'type': 'number'},
        'delayed_launch_ids': {'type': 'array', 'items': {'type': 'string'}},
        'dual_issue_doc_ids': {'type': 'array', 'items': {'type': 'string'}},
        'recommendations': {'type': 'array', 'items': {'type': 'string'}},
    },
    'additionalProperties': False,
}
SCHEMA['required'] = list(SCHEMA['properties'])
PROMPT = """You are a Product Marketing Operations analyst. All input is synthetic.
Return only the JSON object required by the schema. Copy the precomputed adoption_gap_pp, trend_start, trend_end and trend_change_pp from enablement without recalculating. These are percentage-point values, not percentages.
From enablement.regions, identify the lowest adoption_pct and its region. From launches.delayed_records, copy all launch IDs exactly once.
From knowledge_base.action_records, include a doc_id in dual_issue_doc_ids only when both_issues is true. Do not include records where both_issues is false.
Write exactly three distinct recommendations in this order: (1) investigate delayed launches using their IDs, (2) improve adoption in the lowest-performing region using its evidence, (3) assign ownership and review the document with both issues. Do not invent causes, metrics, or targets. Phrase proposals as actions for human review."""


def build_context(m):
    """Derive explicit arithmetic and Boolean evidence from validated source metrics."""
    s, l, k = m['enablement'], m['launches'], m['knowledge_base']
    trend = sorted(s['weekly_trend'], key=lambda row: row['date'])
    return {
        'data_notice': m['data_notice'],
        'launches': {
            'on_schedule_pct': l['on_schedule_pct'], 'target_pct': l['target_pct'],
            'delayed_records': l['delayed_records'],
        },
        'enablement': {
            'actual_adoption_pct': s['adoption_pct'],
            'target_adoption_pct': s['target_pct'],
            'adoption_gap_pp': round(s['adoption_pct'] - s['target_pct'], 2),
            'trend_start': trend[0]['date'], 'trend_end': trend[-1]['date'],
            'trend_change_pp': round(trend[-1]['adoption_pct'] - trend[0]['adoption_pct'], 2),
            'regions': [{'region': name, **stats} for name, stats in s['by_region'].items()],
        },
        'knowledge_base': {
            'freshness_pct': k['freshness_pct'], 'ownership_pct': k['ownership_pct'],
            'target_pct': k['target_pct'], 'unique_action_count': k['unique_action_count'],
            'action_records': [
                {'doc_id': row['doc_id'], 'document': row['document'],
                 'owner': row['owner'], 'days_since_review': int(row['days_since_review']),
                 'overdue': int(row['is_current']) == 0,
                 'unassigned': int(row['has_owner']) == 0,
                 'both_issues': int(row['is_current']) == 0 and int(row['has_owner']) == 0}
                for row in k['action_records']
            ],
        },
    }



def expected_claims(m):
    s, l, k = m['enablement'], m['launches'], m['knowledge_base']
    trend = sorted(s['weekly_trend'], key=lambda x: x['date'])
    region, stats = min(s['by_region'].items(), key=lambda x: x[1]['adoption_pct'])
    return {
        'adoption_gap_pp': s['adoption_pct'] - s['target_pct'],
        'trend_start': trend[0]['date'], 'trend_end': trend[-1]['date'],
        'trend_change_pp': trend[-1]['adoption_pct'] - trend[0]['adoption_pct'],
        'lowest_region': region, 'lowest_region_adoption_pct': stats['adoption_pct'],
        'delayed_launch_ids': sorted(x['launch_id'] for x in l['delayed_records']),
        'dual_issue_doc_ids': sorted(x['doc_id'] for x in k['action_records']
                                     if int(x['is_current']) == 0 and int(x['has_owner']) == 0),
    }


def schema_ok(a):
    if not isinstance(a, dict) or set(a) != set(SCHEMA['required']):
        return False
    for key, spec in SCHEMA['properties'].items():
        value = a[key]
        if spec['type'] == 'number' and not (type(value) in (float, int) and math.isfinite(value)):
            return False
        if spec['type'] == 'string' and not isinstance(value, str):
            return False
        if spec['type'] == 'array' and not (isinstance(value, list) and all(isinstance(x, str) for x in value)):
            return False
    return True


def evaluate(m, a):
    expected = expected_claims(m)
    actual = a if isinstance(a, dict) else {}
    checks = []
    for key, want in expected.items():
        got = actual.get(key)
        if isinstance(want, list):
            ok = isinstance(got, list) and all(isinstance(x, str) for x in got) and sorted(got) == want
        elif isinstance(want, (float, int)):
            ok = type(got) in (float, int) and math.isclose(got, want, abs_tol=0.05, rel_tol=0)
        else:
            ok = got == want
        checks.append({'name': key, 'passed': ok, 'expected': want, 'observed': got})
    recs = actual.get('recommendations')
    rec_format = isinstance(recs, list) and len(recs) == 3 and all(isinstance(x, str) and x.strip() for x in recs)
    passed = sum(c['passed'] for c in checks)
    return {'schema_valid': schema_ok(a), 'claims_passed': passed, 'claims_total': len(checks),
            'claim_pass_rate_pct': round(100 * passed / len(checks), 2), 'checks': checks,
            'recommendation_format_valid': bool(rec_format), 'recommendation_quality': 'human_review_required',
            'limitations': 'Eight structured factual checks; recommendation correctness and completeness require human review. Not directly comparable with the 23 Markdown checks.'}


def render(m, a, evaluation):
    l, s, k = m['launches'], m['enablement'], m['knowledge_base']
    e = expected_claims(m)
    lines = ['# Weekly Product Marketing Operations Report', '',
             'Synthetic demonstration data — not actual Grafana Labs performance.', '',
             '## Verified metrics (generated by Python)',
             f"- Launches: {l['on_schedule']}/{l['total']} on schedule ({l['on_schedule_pct']:g}%), target {l['target_pct']:g}%.",
             f"- Delayed launches: {', '.join(e['delayed_launch_ids'])}.",
             f"- Collateral adoption: {s['adoption_pct']:g}% (target {s['target_pct']:g}%; gap {e['adoption_gap_pp']:+g} pp).",
             f"- Adoption trend: {e['trend_change_pp']:+g} pp, {e['trend_start']} to {e['trend_end']}.",
             f"- Lowest adoption: {e['lowest_region']} ({e['lowest_region_adoption_pct']:g}%).",
             f"- Training completion: {s['training_completion_pct']:g}%; content views: {s['content_views']}.",
             f"- Knowledge base freshness: {k['freshness_pct']:g}%; ownership: {k['ownership_pct']:g}%.",
             f"- Documents requiring action: {k['unique_action_count']}; both issues: {', '.join(e['dual_issue_doc_ids']) or 'none'}.", '',
             '## AI-proposed actions (human review required)']
    if evaluation['schema_valid'] and evaluation['claims_passed'] == evaluation['claims_total'] and evaluation['recommendation_format_valid']:
        lines.extend(f'- {x}' for x in a['recommendations'])
    else:
        lines.append('Withheld: AI output failed validation. Inspect raw_response.txt and structured_evaluation.json.')
    return '\n'.join(lines) + '\n'


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')


def self_test(m):
    a = expected_claims(m) | {'recommendations': ['Review launches.', 'Review adoption.', 'Review documents.']}
    assert evaluate(m, a)['claims_passed'] == 8 and schema_ok(a)
    bad = a | {'dual_issue_doc_ids': a['dual_issue_doc_ids'] + ['KB010'], 'adoption_gap_pp': 22}
    assert evaluate(m, bad)['claims_passed'] == 6
    assert 'Withheld:' in render(m, bad, evaluate(m, bad))
    dup = a | {'delayed_launch_ids': a['delayed_launch_ids'] * 2}
    assert evaluate(m, dup)['claims_passed'] == 7
    assert not schema_ok(a | {'unexpected': 1})
    assert not schema_ok(None)
    context = build_context(m)
    for key in ('adoption_gap_pp', 'trend_start', 'trend_end', 'trend_change_pp'):
        assert context['enablement'][key] == a[key]
    assert sorted(row['doc_id'] for row in context['knowledge_base']['action_records'] if row['both_issues']) == a['dual_issue_doc_ids']
    # Ensure derived context is not hardcoded to the original adoption target.
    changed = json.loads(json.dumps(m))
    changed['enablement']['target_pct'] += 5
    assert math.isclose(build_context(changed)['enablement']['adoption_gap_pp'], a['adoption_gap_pp'] - 5, abs_tol=0.01)
    print('Evidence context tests passed, including changed target.')
    print('Self-tests passed: correct response, wrong gap, extra document, duplicate IDs, invalid schema, release gate.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    m = json.loads((ROOT / 'metrics.json').read_text(encoding='utf-8'))
    if args.self_test:
        self_test(m)
        return
    folder = ROOT / 'experiments' / ('evidence_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    save_json(folder / 'metrics.json', m)
    (folder / 'evidence_assistant.py').write_text(Path(__file__).read_text(encoding='utf-8'), encoding='utf-8')
    context = build_context(m)
    save_json(folder / 'evidence_context.json', context)
    payload = {'model': MODEL, 'messages': [{'role': 'system', 'content': PROMPT + '\nSchema: ' + json.dumps(SCHEMA)},
               {'role': 'user', 'content': json.dumps(context)}], 'format': SCHEMA, 'stream': False, 'think': False,
               'options': {'temperature': 0.1, 'num_ctx': 8192, 'num_predict': 1200}}
    save_json(folder / 'request.json', payload)
    req = Request(URL, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
    print(f'Generating structured response with {MODEL}...', flush=True)
    start = time.perf_counter()
    try:
        with urlopen(req, timeout=300) as response:
            result = json.load(response)
    except (OSError, ValueError) as err:
        (folder / 'error.txt').write_text(str(err), encoding='utf-8')
        raise SystemExit(f'Ollama request failed: {err}. Check that Ollama is running.')
    latency = round(time.perf_counter() - start, 2)
    raw = result.get('message', {}).get('content', '')
    (folder / 'raw_response.txt').write_text(raw, encoding='utf-8')
    try:
        a = json.loads(raw)
    except ValueError:
        a = None
    save_json(folder / 'structured_response.json', a)
    ev = evaluate(m, a)
    ev['run_metadata'] = {'provider': 'ollama', 'model': MODEL, 'latency_seconds': latency,
                          'input_tokens': result.get('prompt_eval_count'), 'output_tokens': result.get('eval_count'),
                          'api_cost_usd': 0.0, 'done_reason': result.get('done_reason'), 'temperature': 0.1}
    ev['experiment'] = 'evidence_enriched'
    ev['input_strategy'] = 'Python-derived arithmetic and per-record Boolean flags; factual score measures assisted extraction, not independent reasoning.'
    ev['generation_complete'] = result.get('done_reason') == 'stop'
    # A truncated response must not be used, even if its parsed claims look valid.
    if not ev['generation_complete']:
        ev['schema_valid'] = False
    save_json(folder / 'structured_evaluation.json', ev)
    (folder / 'verified_report.md').write_text(render(m, a, ev), encoding='utf-8')
    for c in ev['checks']:
        print(f"{'PASS' if c['passed'] else 'FAIL'} | {c['name']}")
    print(f"Schema valid: {ev['schema_valid']}")
    print(f"Factual checks: {ev['claims_passed']}/{ev['claims_total']} ({ev['claim_pass_rate_pct']:.2f}%)")
    print(f'Latency: {latency:.2f} seconds | API cost: $0.00')
    print('Recommendation quality: human review required')
    print(f'Saved results to {folder.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
