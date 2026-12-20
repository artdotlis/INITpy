#!/bin/bash

# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

set -euo pipefail

ROOT="$(dirname "$(realpath "$0")")/../.."
set -a

source "$ROOT/bin/install/env.sh"

echo "Cleaning project tool directories..."

DIRS=("${FNM_HOME:-}" "${UV_HOME:-}" "${PNPM_HOME:-}" "${PNPM_STORE:-}" "${UV_PROJECT_ENVIRONMENT:-}")

for dir in "${DIRS[@]}"; do
    [[ -z "$dir" ]] && continue
    # WARN: skip absolute overrides outside $ROOT, else rm -rf leaves the repo
    if [[ "$dir" != /* ]]; then
        dir="$ROOT/$dir"
    fi
    [[ "$dir" == "$ROOT"/* ]] || continue
    [[ -e "$dir" ]] || continue
    echo "  removing $dir"
    rm -rf -- "${dir:?}"
done

echo "Cleaning project caches, test artifacts, and build output..."

while IFS= read -r dir; do
    [[ -n "$dir" ]] || continue
    echo "  removing ${dir##*/}"
    rm -rf -- "$dir"
done < <(find "$ROOT" \
    \( -path "*/.git" -o -path "$ROOT/.venv" -o -path "*/node_modules" \) -prune \
    -o -type d \( -name ".pytest_cache" -o -name ".ruff_cache" -o -name "__pycache__" \) -print 2>/dev/null)

while IFS= read -r f; do
    [[ -n "$f" ]] || continue
    rm -f -- "$f"
done < <(find "$ROOT" \
    \( -path "*/.git" -o -path "$ROOT/.venv" -o -path "*/node_modules" \) -prune \
    -o -type f -name ".coverage*" -print 2>/dev/null)

if [[ -e "$ROOT/node_modules" ]]; then
    echo "  removing node_modules"
    rm -rf -- "$ROOT/node_modules"
fi

if [[ -e "$ROOT/public" ]]; then
    echo "  removing public"
    rm -rf -- "$ROOT/public"
fi

echo "Done."
