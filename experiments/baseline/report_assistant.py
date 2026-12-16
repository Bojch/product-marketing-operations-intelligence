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
You are a Product Marketing Operations Analyst.

Generate a concise weekly management report using
only the verified business metrics provided.

Rules:
- Never invent numbers, events or causes.
- Use the supplied metrics as the source of truth.
- Distinguish facts from recommendations.
- Identify performance gaps against targets.
- Prioritize actionable recommendations.
- Do not double-count overlapping issues.
- Clearly state that the data is synthetic.

Structure your report using Markdown:

# Weekly Product Marketing Operations Report
## Executive Summary
## Product Launch Performance
## Sales Enablement Performance
## Knowledge Base Health
## Priority Actions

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
