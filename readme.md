your-repo/
├── .ai/
│   └── review.md                        # File 4: Cached static invariants & exclusions
├── .github/
│   ├── CODEOWNERS                       # File 3: Enforces Tier 2/3 human owners on sensitive paths
│   ├── pull_request_template.md         # File 2: Spec, risk tier, provenance & rollback checklist
│   └── workflows/
│       └── ai-tiered-review.yml         # File 9: Fail-fast CI workflow + risk router
├── .specs/
│   └── BILL-412-partial-refunds.md      # File 1: Concise spec with acceptance criteria & non-goals
├── schemas/
│   └── review-findings.schema.json      # File 7: Strict JSON contract for reviewer output
└── scripts/
    ├── run-security-baseline.sh         # File 5: Secrets, SAST & anti-tampering checks
    ├── slice_context.py                 # File 6: AST diff + direct callers + failing test slicer
    └── run_reviewer.py                  # File 8: Cache-first LLM caller, cost logger & audit writer