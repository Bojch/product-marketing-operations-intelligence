import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent

MODEL = "qwen3:1.7b"
API_URL = "http://localhost:11434/api/chat"

# Load verified business metrics
metrics = json.loads(
    (ROOT / "metrics.json").read_text(encoding="utf-8")
)

# Define the assistant's role and instructions
SYSTEM_PROMPT = """
You are a senior Product Marketing Operations Analyst
preparing a weekly management report.

DATA GOVERNANCE:
- Use only the supplied JSON data.
- Explicitly state that this is synthetic data.
- Never invent metrics, events, or root causes.
- Distinguish observed facts from proposed actions.
- Do not assume that all metrics cover the same period.

REPORTING RULES:
- Use percentage points when comparing two percentages.
- Compare actual performance against supplied targets.
- Use the first and last dates from weekly_trend.
- Do not describe a multi-week trend as a weekly change.
- Use unique_action_count for documents requiring action.
- Do not double-count overlapping issues.
- Preserve the exact names and IDs of affected records.

Use the following Markdown structure and metric labels.
Replace placeholders with values from the supplied JSON.

# Weekly Product Marketing Operations Report

## Executive Summary
Summarize performance, target gaps and major risks.
Include the synthetic data disclosure.

## Product Launch Performance
- Total Launches: [count]
- On-Schedule: [count] ([percentage]%)
- Delayed Launches: [count]

Compare overall performance against target.
Identify the lowest-performing product.
List every delayed launch with its ID, product and region.

## Sales Enablement Performance
- Eligible Reps: [count]
- Active Reps: [count]
- Adoption Rate: [percentage]%
- Training Completion: [percentage]%
- Content Views: [count]

Describe adoption improvement using both ISO dates
from the first and last weekly observations.
Express the target gap in percentage points below
or above target, as appropriate.
Identify the lowest-performing region by name and
include its adoption percentage on the same line.

## Knowledge Base Health
- Total Documents: [count]
- Freshness: [percentage]%
- Ownership: [percentage]%
- Overdue Documents: [count]
- Unassigned Documents: [count]
- Both Issues: [count]
- Unique Action Count: [count]

Compare freshness and ownership against target.
Name every document that is both overdue and unassigned.

## Priority Actions
Provide three specific, evidence-based recommendations.
Reference affected regions, products, launch IDs
or document names.
Explain why each action is needed.
Present unknown causes as questions to investigate,
not established facts.

Before finalizing, verify that all required metrics,
sections, dates, identifiers and document names are present.

Keep the report under 500 words.
"""


# Prepare the API request
payload = {
    "model": MODEL,
    "messages": [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": json.dumps(metrics, indent=2)
        }
    ],
    "stream": False,
    "think": False,
    "options": {
        "temperature": 0.1,
        "num_ctx": 8192,
        "num_predict": 1200
    }
}

request = Request(
    API_URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

print(f"Generating report using {MODEL}...")

start = time.perf_counter()

try:
    with urlopen(request, timeout=300) as response:
        result = json.load(response)
except URLError as error:
    raise SystemExit(
        f"Could not connect to Ollama: {error}\n"
        "Make sure the Ollama application is running."
    )

elapsed = time.perf_counter() - start

report = result["message"]["content"].strip()

if not report:
    raise SystemExit("The model returned an empty report.")

# Save the generated report
output = ROOT / "weekly_report.md"
output.write_text(report, encoding="utf-8")

# Record model performance
run_metadata = {
    "provider": "ollama",
    "model": MODEL,
    "latency_seconds": round(elapsed, 2),
    "input_tokens": result.get("prompt_eval_count", 0),
    "output_tokens": result.get("eval_count", 0),
    "api_cost_usd": 0.0,
    "done_reason": result.get("done_reason"),
    "temperature": 0.1
}

(ROOT / "run_metadata.json").write_text(
    json.dumps(run_metadata, indent=2),
    encoding="utf-8"
)

print("\n" + report)
print("\n" + "=" * 50)
print(f"Model: {MODEL}")
print(f"Generation time: {elapsed:.2f} seconds")
print("API cost: $0.00")
print("Saved weekly_report.md")
print("Saved run_metadata.json")

if result.get("done_reason") == "length":
    print("Warning: Report may have been truncated.")
