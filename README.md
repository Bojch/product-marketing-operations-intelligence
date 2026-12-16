# Product Marketing Operations Intelligence (PMOI)

**Business analytics, local AI reporting and LLM evaluation in Grafana**

Independent portfolio project by Bojan Mircheski. Built as a demonstration of how Product Marketing Operations could combine operational reporting, AI experimentation and evidence-based decision support. Not affiliated with Grafana Labs.

## Overview

Product Marketing teams need reliable information about launch delivery, sales enablement adoption and knowledge base health. This prototype centralizes these metrics, identifies exceptions requiring attention and explores how an AI assistant can turn verified data into management reports without sacrificing factual accuracy.

The Grafana Cloud dashboard contains 19 panels across five sections: Executive Overview, Product Launch Operations, Sales Enablement, Knowledge Base Health, and AI Evaluation & Observability. Four source panels share their query results with dependent visualizations. Business data is synthetic; AI experiment measurements were recorded on a local Apple M1 MacBook Air with 8 GB of memory.

## Business analytics

| Metric | Demo result | Illustrative target |
|---|---:|---:|
| On-time launches | 92% (23/25) | 90% |
| Latest sales collateral adoption | 78% (117/150) | 80% |
| Document freshness | 75% (9/12) | 90% |
| Document ownership | 83.3% (10/12) | 90% |

- Launch exception reporting identifies two delayed records, L007 and L019.
- Weighted collateral adoption improved from 56% to 78% across eight weekly observations; APAC remains below target at 60%.
- The knowledge base action queue identifies four unique documents that are overdue or unassigned, without double-counting overlapping issues.

## Architecture

```mermaid
flowchart TD
  A[Synthetic CSV business records] --> B[Grafana TestData source panels]
  B --> C[Shared query results and transformations]
  C --> D[Business dashboard]
  A --> E[Python analytics and validation]
  E --> F[Verified metrics JSON]
  F --> G[Ollama / Qwen3 1.7B]
  G --> H[Structured claims and recommendations]
  H --> I[Deterministic factual validation]
  I --> J[Verified report / human review]
  I --> K[Experiment results]
  K -->|Manual CSV transfer| L[Grafana AI evaluation dashboard]
```

Python computes metrics and validates claims; the LLM provides analysis and suggested actions. The final workflow enriches the model's context with precomputed evidence and withholds AI recommendations when validation fails. Passing factual checks does not establish recommendation quality.

## AI experiments

All four experiments used Qwen3 1.7B through the local Ollama API, at temperature 0.1. No paid API was used.

| Experiment | Evaluator | Checks passed | Pass rate | Latency |
|---|---|---:|---:|---:|
| E001 — Baseline | Markdown | 17/23 | 73.91% | 35.04 s |
| E002 — Improved prompt | Markdown | 19/23 | 82.61% | 32.58 s |
| E003 — Structured output | Strict factual | 5/8 | 62.50% | 17.91 s |
| E004 — Evidence enriched | Strict factual | 8/8 | 100.00% | 14.30 s |

### Findings and design decisions

1. Prompt optimization improved measured compliance by 8.70 percentage points, but introduced a heading regression and did not eliminate incorrect conclusions.
2. The original evaluator checked whether expected evidence appeared, without always detecting extra incorrect claims. A schema-constrained response and exact-match checks addressed this limitation.
3. Structured output alone was insufficient: the model returned valid JSON while miscalculating adoption gaps and including incorrect document IDs.
4. Evidence enrichment and deterministic validation improved the result from 5/8 to 8/8 on the same factual checks. Python computes relationships that the small model struggled to infer.

Observed latency decreased from 35.04 s to 14.30 s across the first and fourth configurations (59.2%); this is a descriptive comparison, not a controlled speed benchmark. API expenditure was $0.00; local hardware and electricity are not included.

## Reproduce locally

Requirements: Python 3, Ollama with `qwen3:1.7b`, and a Grafana instance supporting the V2 dashboard layout. Python scripts use the standard library. Run from the repository root:

```bash
ollama pull qwen3:1.7b
python3 analyze.py
python3 structured_assistant.py --self-test
python3 evidence_assistant.py --self-test
python3 evidence_assistant.py
```

Keep Ollama running during inference. The final assistant writes timestamped experiment files, including its request, response, evaluation and report. Review the report before use.

To reproduce the dashboard, create a TestData data source named `PMOI - Synthetic Data`, then import `grafana/pmoi-dashboard.json` and map the TestData source when prompted. Keep the historical date range and expand the rows if dependent panels do not load. The export contains the CSV queries and visualization configuration. Update the AI Experiment Records panel from `data/ai_experiments.csv` if needed. Import into another Grafana instance has not yet been runtime-tested.

## Limitations

- Business records and performance targets are fictional; no internal Grafana Labs data is used.
- Four single inference runs on one synthetic dataset do not demonstrate statistical reliability or generalization. The two evaluation suites are intentionally not compared as a single quality trend.
- The final experiment changes both prompt and context. It measures the combined approach, not the isolated effect of either variable.
- The eight strict checks cover selected factual claims, not all possible hallucinations or recommendation quality. Human review remains necessary.
- Experiment telemetry is manually transferred into Grafana. This is a prototype, not a real-time production monitoring pipeline.
- Public rendering and cross-instance import depend on Grafana data source and layout support. The JSON is provided for reproducibility.

## Next steps

Repeat runs on held-out datasets, add independent recommendation assessment, automate experiment telemetry ingestion and optionally compare additional local or hosted models against the same tests.
