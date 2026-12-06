#!/usr/bin/env bash
set -euo pipefail

BASE_REF="${1:-origin/main}"
CHANGED_FILES=$(git diff --name-only "${BASE_REF}...HEAD")

echo "1. Checking for governance & anti-tampering violations..."
# Block PRs where a coding agent attempts to skip or disable tests in the diff
if git diff "${BASE_REF}...HEAD" -- 'tests/' | grep -qE '^\+.*(@pytest\.mark\.skip|pytest\.skip|\.only\(|xit\(|xdescribe\()'; then
  echo "BLOCKED: Diff introduces skipped or disabled tests."
  exit 1
fi

# Block edits to protected AI rules or CI workflows when authored by a bot/agent
if [[ "${PR_AUTHOR_IS_AGENT:-false}" == "true" ]]; then
  if echo "$CHANGED_FILES" | grep -qE '^(\.ai/|\.github/workflows/|\.github/CODEOWNERS)'; then
    echo "BLOCKED: Automated agent PRs cannot modify governance rules or CI workflows."
    exit 1
  fi
fi

echo "2. Running deterministic secrets & SAST baseline..."
gitleaks detect --source . --no-git --redact
semgrep scan --config auto --error --quiet

echo "Deterministic security & anti-tampering baseline passed."