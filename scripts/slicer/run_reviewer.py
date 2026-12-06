import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path
from openai import OpenAI  # Works with OpenAI-compatible or enterprise gateway endpoints

# Representative pricing ($ per 1M tokens) for internal FinOps telemetry
PRICING = {"input": 2.00, "cached_input": 0.20, "output": 10.00}

def build_static_prefix(rules_path: str, schema_path: str) -> str:
    """Byte-for-byte stable prefix across PRs to maximize prompt cache hits."""
    rules = Path(rules_path).read_text(encoding="utf-8")
    schema = Path(schema_path).read_text(encoding="utf-8")
    return (
        "You are an independent, high-precision code verification agent.\n"
        "Inspect ONLY the provided AST diff slices against the spec and repository invariants.\n"
        "Return strict JSON matching the schema below. Never output prose.\n\n"
        f"=== REPOSITORY INVARIANTS ===\n{rules}\n\n"
        f"=== OUTPUT JSON SCHEMA ===\n{schema}"
    )

def write_audit_record(audit_path: str, metadata: dict, findings: dict, usage: dict) -> None:
    record = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "commit_sha": os.getenv("GITHUB_SHA", "local"),
        "pr_number": os.getenv("PR_NUMBER", "local"),
        "policy_version": "2.4.0",
        "risk_tier": metadata["risk_tier"],
        "model_id": metadata["model_id"],
        "verdict": findings["verdict"],
        "blocking_count": sum(1 for f in findings["findings"] if f["severity"] == "blocking"),
        "token_usage": usage,
    }
    canonical = json.dumps(record, sort_keys=True).encode("utf-8")
    record["sha256_digest"] = hashlib.sha256(canonical).hexdigest()
    Path(audit_path).write_text(json.dumps(record, indent=2), encoding="utf-8")

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--static-rules", required=True)
    parser.add_argument("--schema", required=True)
    parser.add_argument("--slice", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--tier", required=True)
    parser.add_argument("--audit-out", default="audit-record.json")
    args = parser.parse_args()

    client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.getenv("LLM_BASE_URL"))
    static_prefix = build_static_prefix(args.static_rules, args.schema)
    dynamic_tail = Path(args.slice).read_text(encoding="utf-8")

    # Static prefix first (cacheable); dynamic PR slice strictly last
    response = client.chat.completions.create(
        model=args.model,
        temperature=0.0,
        max_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", "1500")),
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": static_prefix},
            {"role": "user", "content": f"=== PR SPEC & AST CONTEXT SLICE ===\n{dynamic_tail}"},
        ],
    )

    findings = json.loads(response.choices[0].message.content)
    u = response.usage
    cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", 0) or 0
    fresh_in = max(u.prompt_tokens - cached, 0)
    est_cost = (
        (fresh_in * PRICING["input"] + cached * PRICING["cached_input"] + u.completion_tokens * PRICING["output"])
        / 1_000_000
    )

    usage_summary = {
        "fresh_input_tokens": fresh_in,
        "cached_input_tokens": cached,
        "output_tokens": u.completion_tokens,
        "estimated_usd": round(est_cost, 5),
    }

    write_audit_record(args.audit_out, {"risk_tier": args.tier, "model_id": args.model}, findings, usage_summary)
    print(json.dumps({"findings": findings, "usage": usage_summary}, indent=2))

    # Fail CI deterministically if any blocking invariant was violated
    if findings["verdict"] != "pass" or any(f["severity"] == "blocking" for f in findings["findings"]):
        sys.exit(1)

if __name__ == "__main__":
    main()