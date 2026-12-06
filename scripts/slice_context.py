import ast
import json
import re
import subprocess
import sys
from pathlib import Path

# (For polyglot repositories—TypeScript, Java, Go, Python — 
# swap Python’s built-in ast module 
# for tree-sitter while keeping the exact same JSON contract.)

EXCLUDED = ("package-lock.json", "poetry.lock", "yarn.lock", ".min.js", ".snap", "generated/")

def git_changed_files(base_ref: str) -> list[str]:
    out = subprocess.check_output(["git", "diff", "--name-only", f"{base_ref}...HEAD"], text=True)
    return [f for f in out.splitlines() if f.endswith(".py") and Path(f).exists() and not any(x in f for x in EXCLUDED)]

def git_changed_lines(base_ref: str, filepath: str) -> set[int]:
    diff = subprocess.check_output(["git", "diff", "-U0", f"{base_ref}...HEAD", "--", filepath], text=True)
    changed = set()
    for line in diff.splitlines():
        if line.startswith("@@"):
            hunk = line.split(" ")[2].lstrip("+")
            start, *rest = hunk.split(",")
            count = int(rest[0]) if rest else 1
            changed.update(range(int(start), int(start) + max(count, 1)))
    return changed

def find_direct_callers(symbol: str, exclude_file: str, max_hits: int = 5) -> list[dict]:
    """Find concise caller signatures referencing the modified symbol."""
    cmd = ["git", "grep", "-n", "-w", symbol, "--", "*.py"]
    result = subprocess.run(cmd, text=True, capture_output=True)
    callers = []
    for line in result.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) == 3 and parts[0] != exclude_file:
            callers.append({"file": parts[0], "line": int(parts[1]), "snippet": parts[2].strip()})
            if len(callers) >= max_hits:
                break
    return callers

def extract_ast_slices(filepath: str, changed_lines: set[int]) -> list[dict]:
    source = Path(filepath).read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source, filename=filepath)
    slices = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start, end = node.lineno, getattr(node, "end_lineno", node.lineno)
            if any(start <= ln <= end for ln in changed_lines):
                slices.append({
                    "file": filepath,
                    "symbol": node.name,
                    "lines": f"{start}-{end}",
                    "code": "\n".join(lines[start - 1 : end]),
                    "direct_callers": find_direct_callers(node.name, filepath),
                })
    return slices

def parse_failing_test_spans(junit_or_log_path: str | None) -> list[str]:
    """Extract only short FAILED summary lines instead of dumping 20k-token stack traces."""
    if not junit_or_log_path or not Path(junit_or_log_path).exists():
        return []
    text = Path(junit_or_log_path).read_text(encoding="utf-8")
    return re.findall(r"(?:FAILED|AssertionError).*$", text, flags=re.MULTILINE)[:10]

if __name__ == "__main__":
    base_ref = sys.argv[sys.argv.index("--base") + 1]
    out_file = sys.argv[sys.argv.index("--out") + 1]
    spec_path = sys.argv[sys.argv.index("--spec") + 1] if "--spec" in sys.argv else None
    test_log = sys.argv[sys.argv.index("--test-log") + 1] if "--test-log" in sys.argv else None

    payload = {
        "spec": Path(spec_path).read_text(encoding="utf-8") if spec_path and Path(spec_path).exists() else "",
        "slices": [],
        "failing_test_spans": parse_failing_test_spans(test_log),
    }
    for fp in git_changed_files(base_ref):
        payload["slices"].extend(extract_ast_slices(fp, git_changed_lines(base_ref, fp)))

    Path(out_file).write_text(json.dumps(payload, indent=2), encoding="utf-8")