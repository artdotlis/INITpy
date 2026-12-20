#!/bin/bash

# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

set -euo pipefail
ROOT="$(dirname "$(realpath "$0")")/../.."

# WARN: PKG and the env-file vars live in package.env; source env.sh or standalone runs die on set -u.
source "$ROOT/bin/install/env.sh"

ROOT_ENV="$ROOT/package.env"
DOCKER_DIR="$ROOT/configs/docker"

ENV_FILES=( "$ROOT_ENV" "$ROOT/$SCA_ENV" "$ROOT/$DOC_ENV")

ALL_ENV=(
    "HOME"
    "PATH"
)

IGNORE_ENV=(
    "^UV_.*$"
    "^CMD$"
    "^UV$"
)

SCAN_EXCLUDE=(
    --exclude-dir=__pycache__
    --exclude-dir=.pnpm
    --exclude-dir=.venv
    --exclude-dir=node_modules
)

should_ignore() {
    local name="$1"
    for pattern in "${IGNORE_ENV[@]}"; do
        if [[ "$name" =~ $pattern ]]; then
            return 0
        fi
    done
    return 1
}

check_env_uniqueness() {
    cmd="$(awk 'match($0, /^[A-Za-z_][A-Za-z0-9_]*=/) {print substr($0, RSTART, RLENGTH-1)}' "$1")"
    while IFS= read -r name; do
            [[ -z "$name" ]] && continue
            for known in "${ALL_ENV[@]}"; do
                if [[ "$known" = "$name" ]]; then
                    echo "found duplicate in $1 -> $name [FAIL]"
                    return 1
                fi
            done
            ALL_ENV+=("$name")
    done <<<"$cmd"
    return 0
}

check_name_occurrence() {
    norm_reg="\${\?$1}\?"
    printf -v make_reg '\\$(%s)\\|{{%s}}\\|\\$%s' "$1" "$1" "$1"
    docker_reg="\${\?$1}\?\|environment:[[:space:]]*$1"
    if [[ "$2" = 1 ]]; then
        norm_reg="$1[[:space:]]*=[A-Za-z0-9]*"
        make_reg="$1[[:space:]]*[:+?]\?=[A-Za-z0-9]*\|define[[:space:]]*$1"
        docker_reg="$1[[:space:]]*[:=][A-Za-z0-9]*"
    fi
    if [[ "$(grep -Rnw "$ROOT/bin" -e "$norm_reg" | wc -l)" -gt 0 ]]; then
        return 0
    fi
    if [[ "$(grep -cwe "$make_reg" "$ROOT/justfile")" -gt 0 ]]; then
        return 0
    fi
    local dockerfile
    for dockerfile in "$DOCKER_DIR"/*.Dockerfile; do
        [[ -f "$dockerfile" ]] || continue
        if [[ "$(grep -cwe "$docker_reg" "$dockerfile")" -gt 0 ]]; then
            return 0
        fi
    done
    if [[ "$(grep -cwe "$docker_reg" "$ROOT/docker-compose.yml")" -gt 0 ]]; then
        return 0
    fi
    if [[ "$(grep -cwe "$norm_reg" "$ROOT/lefthook.yml")" -gt 0 ]]; then
        return 0
    fi
    if [[ "$(grep -Rnw "$ROOT/.devcontainer" -e "$docker_reg" | wc -l)" -gt 0 ]]; then
        return 0
    fi
    if [[ "$(grep -Rnw "$ROOT/configs" -e "$norm_reg" | wc -l)" -gt 0 ]]; then
        return 0
    fi
    if [[ "$(grep "${SCAN_EXCLUDE[@]}" -Rnw "$PKG" -e "$norm_reg" | wc -l)" -gt 0 ]]; then
        return 0
    fi
    if [[ "$2" = 1 ]]; then
        return 1
    fi
    if [[ "$(grep "${SCAN_EXCLUDE[@]}" -Rnw "$PKG" -e "$1" | wc -l)" -gt 0 ]]; then
        return 0
    fi
    return 1
}

check_name_rev_occurrence() {
    while IFS= read -r name; do
            [[ -z "$name" ]] && continue
            if should_ignore "$name"; then
                continue
            fi
            found=0
            for known in "${ALL_ENV[@]}"; do
                if [[ "$known" = "$name" ]]; then
                    found=1
                    break
                fi
            done
            if [[ "$found" = 0 ]]; then
                if ! check_name_occurrence "$name" 1; then
                    echo "[FAIL] could not find $name -> $1"
                    return 1
                fi
                echo "[OK] $name found"
            fi
            ALL_ENV+=("$name")
    done <<<"$(awk "$2" "$1")"
    return 0
}

echo "checking env files"
for env in "${ENV_FILES[@]}"; do
    if [[ ! -f "$env" ]]; then
        echo "missing env file -> $env"
        continue
    fi
    if ! check_env_uniqueness "$env"; then
        exit 1
    fi
    echo "[OK] $env"
done
echo "-- occurrence check --"
for name in "${ALL_ENV[@]}"; do
    if should_ignore "$name"; then
        continue
    fi
    if ! check_name_occurrence "$name" 0; then
        echo "[FAIL] could not find $name"
        exit 1
    fi
    echo "[OK] $name found"
done
echo "-- reverse occurrence check --"
cmd='{
    while (match($0, /\$[({][A-Z_]+[A-Z0-9_]*[)}]/)) {
        print substr($0, RSTART+2, RLENGTH-3);
        $0 = substr($0, RSTART+RLENGTH)
    }
}'
cmd_just='{
    while (match($0, /\{\{[A-Z_]+[A-Z0-9_]*\}\}/)) {
        print substr($0, RSTART+2, RLENGTH-4);
        $0 = substr($0, RSTART+RLENGTH)
    }
    while (match($0, /\$[({][A-Z_]+[A-Z0-9_]*[)}]/)) {
        print substr($0, RSTART+2, RLENGTH-3);
        $0 = substr($0, RSTART+RLENGTH)
    }
}'
if ! check_name_rev_occurrence "$ROOT/justfile" "$cmd_just"; then
    exit 1
fi
if ! check_name_rev_occurrence "$ROOT/docker-compose.yml" "$cmd"; then
    exit 1
fi

while IFS= read -r file; do
    if ! check_name_rev_occurrence "$file" "$cmd"; then
        exit 1
    fi
done <<<"$(find "$ROOT/.devcontainer" -type f -not -path '*__pycache__*' -not -path '*/.venv/*' -not -path '*/node_modules/*' -not -path '*/.pnpm/*')"

while IFS= read -r file; do
    if ! check_name_rev_occurrence "$file" "$cmd"; then
        exit 1
    fi
done <<<"$(find "$ROOT/configs" -type f -not -path '*__pycache__*' -not -path '*/.venv/*' -not -path '*/node_modules/*' -not -path '*/.pnpm/*')"

while IFS= read -r file; do
    if ! check_name_rev_occurrence "$file" "$cmd"; then
        exit 1
    fi
done <<<"$(find "$PKG" -type f -not -path '*__pycache__*' -not -path '*/.venv/*' -not -path '*/node_modules/*' -not -path '*/.pnpm/*' -regex '.*/packages/[^/]*/[^/]*')"

cmd='{
    while (match($0, /\$[A-Z_]+[A-Z0-9_]*/)) {
        print substr($0, RSTART+1, RLENGTH-1);
        $0 = substr($0, RSTART+RLENGTH)
    }
}'
while IFS= read -r file; do
    if ! check_name_rev_occurrence "$file" "$cmd"; then
        exit 1
    fi
done <<<"$(find "$ROOT/bin" -type f -not -path '*__pycache__*' -not -path '*/.venv/*' -not -path '*/node_modules/*' -not -path '*/.pnpm/*')"

while IFS= read -r file; do
    if ! check_name_rev_occurrence "$file" "$cmd"; then
        exit 1
    fi
done <<<"$(find "$PKG" -type f -not -path '*__pycache__*' -not -path '*/.venv/*' -not -path '*/node_modules/*' -not -path '*/.pnpm/*' -regex '.*/packages/[^/]*/bin/.*')"
