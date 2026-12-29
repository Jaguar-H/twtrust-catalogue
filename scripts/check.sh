#!/usr/bin/env bash
# Local quality gate. There is no CI service: this script is the gate.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
if [[ ! -x "$PYTHON" ]]; then
    echo "error: no virtualenv at $ROOT/.venv — see README install steps" >&2
    exit 1
fi

echo "== ruff =="
"$PYTHON" -m ruff check src tests

echo "== pytest =="
"$PYTHON" -m pytest

echo "== hygiene =="
fail=0

if [[ -e .env ]]; then
    echo "FAIL: .env must never exist in this repository" >&2
    fail=1
fi

for path in .github Dockerfile docker-compose.yml docker-compose.yaml; do
    if [[ -e "$path" ]]; then
        echo "FAIL: local-only policy forbids $path" >&2
        fail=1
    fi
done

if grep -rIn --include='*.py' '0\.0\.0\.0' src >/dev/null 2>&1; then
    echo "FAIL: wildcard bind address found in src/" >&2
    fail=1
fi

if grep -rIn --include='*.py' --include='*.md' --exclude='test_repo_hygiene.py' \
        'BEGIN .*PRIVATE KEY' src tests >/dev/null 2>&1; then
    echo "FAIL: private key material found" >&2
    fail=1
fi

if [[ $fail -ne 0 ]]; then
    exit 1
fi

echo "gate passed"
