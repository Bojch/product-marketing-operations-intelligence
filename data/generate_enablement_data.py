"""Generate synthetic weekly sales enablement metrics for a Grafana portfolio demo."""
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime(2026, 10, 25, tzinfo=timezone.utc)
# Eligible reps, weekly active reps, cumulative trained reps, views per active rep.
REGIONS = {
    'EMEA': (50, [31, 33, 35, 38, 40, 41, 43, 45], [29, 32, 35, 38, 41, 43, 45, 47], 12),
    'AMER': (60, [34, 36, 39, 42, 44, 46, 48, 48], [31, 36, 41, 44, 47, 49, 51, 54], 10),
    'APAC': (40, [19, 20, 22, 23, 24, 23, 24, 24], [17, 20, 23, 25, 27, 28, 29, 30], 8),
}
rows = []
for i in range(8):
    week = START + timedelta(weeks=i)
    for region, (eligible, active, trained, views_per_rep) in REGIONS.items():
        rows.append((week.strftime('%Y-%m-%dT%H:%M:%SZ'), region, eligible, active[i], trained[i], active[i] * views_per_rep + i * 7))
        assert 0 <= active[i] <= eligible and 0 <= trained[i] <= eligible

output = Path(__file__).with_name('sales_enablement_weekly.csv')
with output.open('w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['time', 'region', 'eligible_reps', 'active_reps', 'trained_reps', 'content_views'])
    writer.writerows(rows)
latest = rows[-3:]
print(f'Wrote {len(rows)} rows to {output}')
print('Latest week:', sum(r[3] for r in latest), '/', sum(r[2] for r in latest), 'active; ', sum(r[4] for r in latest), 'trained; ', sum(r[5] for r in latest), 'views')
