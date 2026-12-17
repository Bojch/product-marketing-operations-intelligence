# Product Marketing Operations Intelligence (PMOI)

**[Open the live Grafana dashboard](https://fearlesscarrot337.grafana.net/public-dashboards/98a09bd87f2247b396408b44b6753449)** · [View the dashboard JSON](grafana/pmoi-dashboard.json) · [Run the project locally](#run-the-project-locally)

**Where should the Product Marketing team focus this week?** I built a Grafana dashboard that brings together launch delivery, sales collateral adoption and knowledge base health. I also tested whether a local AI assistant could report the findings accurately.

*Independent portfolio project by Bojan Mircheski. The business records and targets are synthetic. The AI measurements come from local experiments. This project is unaffiliated with Grafana Labs.*

![Executive overview showing on-time launches at 92%, sales collateral adoption at 78%, document freshness at 75% and eight of eight AI factual checks passed](grafana/pmoi-overview.jpg)

## What I would bring to the weekly review

**Start with APAC.** In the week ending 13 December 2026, 117 of 150 eligible reps used sales collateral. Overall adoption reached 78%, just two percentage points below target. The regional breakdown tells a different story. EMEA reached 90%, AMER reached 80% and APAC reached 60%.

In APAC, 24 of 40 eligible reps were active. With the same headcount, **eight more active reps** would bring the region to 80%. I would ask regional sales leads to review how reps find and use collateral before proposing more training.

| Area | Finding | Follow-up |
| --- | --- | --- |
| Product launches | 23 of 25 launches were on time, above the 90% target. | Review the two delays with the launch owners for Tempo in APAC (L007) and Grafana Cloud in AMER (L019). |
| Document freshness | 9 of 12 documents met the 90-day review window, below the 90% target. | Schedule reviews for the three overdue documents. |
| Document ownership | 10 of 12 documents had owners. | Assign the two unowned documents, starting with the overdue Continuous Profiling Deck (KB007). |

The knowledge base queue contains **four distinct documents**. KB007 appears in both problem groups, so counting it once keeps the workload estimate accurate.

![Sales enablement and knowledge base panels showing the adoption trend, regional performance and documents requiring action](grafana/pmoi-operations.jpg)

## Can an AI assistant report these numbers reliably?

In one run, the model returned valid JSON and still got three facts wrong. It reported a positive adoption gap when adoption was below target, understated the eight-week increase and flagged extra documents as both overdue and unassigned.

I moved those calculations into Python. The final assistant receives the computed facts alongside the source metrics. A validator checks its factual claims and withholds recommendations when validation fails. A reviewer still needs to judge whether the proposed actions make sense.

| Check | Structured output run | Verified result |
| --- | ---: | ---: |
| Adoption minus target | +3.33 pp | −2 pp |
| Change from 25 October to 13 December | +14.67 pp | +22 pp (56% to 78%) |
| Documents both overdue and unassigned | KB007, KB003, KB010 | KB007 |

*pp = percentage points. Overall adoption uses total active reps divided by total eligible reps across regions.*

### Experiment results

I ran Qwen3 1.7B locally through Ollama on an Apple M1 MacBook Air with 8 GB of memory. Each configuration ran once at temperature 0.1. Paid API cost was $0, excluding hardware and electricity.

| Experiment | Evaluation | Checks passed | Pass rate | Latency |
| --- | --- | ---: | ---: | ---: |
| E001 · Baseline | Markdown | 17/23 | 73.91% | 35.04 s |
| E002 · Improved prompt | Markdown | 19/23 | 82.61% | 32.58 s |
| E003 · Structured output | Strict factual | 5/8 | 62.50% | 17.91 s |
| E004 · Evidence enriched | Strict factual | 8/8 | 100.00% | 14.30 s |

Compare results **within each evaluation**. The 23 Markdown checks cover evidence, formatting and instruction adherence. The eight factual checks test selected values and exact record IDs. The final run passed all eight, but the experiment changed both prompt and context. A single run cannot establish general accuracy, recommendation quality or a reliable speed improvement.

![Grafana panels comparing experiment latency, prompt compliance and the two strict factual evaluations](grafana/pmoi-ai-evaluation.jpg)

## How it works

- **Grafana Cloud** displays 19 panels across five sections. Four source panels share their query results with the other data visualizations. The dashboard export embeds the CSV data.
- **[Python analytics](analyze.py)** computes metrics from the [business records](data/). The [structured assistant](structured_assistant.py) and [evidence-enriched assistant](evidence_assistant.py) illustrate the two factual evaluation approaches.
- **[Experiment records](experiments/)** preserve the runs for review. I transfer measurements into Grafana manually. The dashboard shows recorded experiments and does not run inference when opened.

## Run the project locally

Use Python 3 and Ollama. The Python scripts use the standard library. Start Ollama and run these commands from the repository root.

```bash
ollama pull qwen3:1.7b
python3 analyze.py
python3 structured_assistant.py --self-test
python3 evidence_assistant.py --self-test
python3 evidence_assistant.py
```

The final command writes timestamped experiment files, including the request, response, evaluation and report. Review the report before using its recommendations. Results may vary between runs.

### Import the dashboard

1. In a Grafana instance supporting the V2 dashboard layout, create a TestData source named `PMOI - Synthetic Data`.
2. Import [pmoi-dashboard.json](grafana/pmoi-dashboard.json) and select that source if prompted.
3. Keep the saved historical date range and expand the rows to inspect the shared queries. To show new runs, update the AI Experiment Records panel with the latest experiment data.

The public dashboard runs in Grafana Cloud. Importing the export into a separate instance remains untested.

## Next steps

Repeat each configuration on unseen datasets, have reviewers independently score the recommendations and automate the transfer of experiment metrics into Grafana.
