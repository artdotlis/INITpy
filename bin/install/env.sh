#!/bin/bash

# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense


set -euo pipefail

ROOT="$(dirname "$(realpath "${BASH_SOURCE[0]}")")/../.."
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "env.sh is not meant to be executed; source it" >&2
    exit 1
fi

declare -A SEEN_FILES=()
declare -a KEYS=()
declare -a VALS=()
declare -A KEY_IDX=()

add() {
    local key="$1"
    local value="$2"
    if [[ -n "${KEY_IDX[$key]:-}" ]]; then
        VALS[${KEY_IDX[$key]}]="$value"
    else
        KEY_IDX[$key]="${#KEYS[@]}"
        KEYS+=("$key")
        VALS+=("$value")
    fi
}

load_env_file() {
    local env_file="$1"

    if [[ "$env_file" != /* ]]; then
        env_file="$(cd "$(dirname "$env_file")" && pwd)/$(basename "$env_file")"
    fi

    if [[ -f "$env_file" && -z "${SEEN_FILES[$env_file]+x}" ]]; then
        SEEN_FILES[$env_file]=1

        local line key value potential_path
        # shellcheck disable=SC2094
        while IFS= read -r line || [ -n "$line" ]; do
            [[ "$line" =~ ^[[:space:]]*# ]] && continue
            [[ -z "$line" ]] && continue

            if [[ "$line" =~ ^[[:space:]]*([A-Za-z_][A-Za-z0-9_]*)[[:space:]]*=(.*)$ ]]; then
                key="${BASH_REMATCH[1]}"
                value="${BASH_REMATCH[2]}"

                value="${value%\"}"
                value="${value#\"}"
                value="${value%\'}"
                value="${value#\'}"

                add "$key" "$value"

                if [[ -f "$value" && "$value" =~ (^\.env|\.env$) && ! "$value" =~ license ]]; then
                    potential_path="$value"
                    if [[ "$potential_path" != /* ]]; then
                        potential_path="$(dirname "$env_file")/$potential_path"
                    fi
                    load_env_file "$potential_path"
                fi
            fi
        done < "$env_file"
    fi
}

load_env_file "$ROOT/package.env"

for i in "${!KEYS[@]}"; do
    key="${KEYS[$i]}"
    if [[ -z "${!key+x}" ]]; then
        printf -v "$key" '%s' "${VALS[$i]}"
        export "${key?}"
    fi
done

# WARN: package.env wins over ambient UV_*/PNPM_*/FNM_* dirs, else installers land outside $ROOT.
for key in UV_CACHE_DIR UV_HOME UV_INSTALL_DIR UV_PYTHON_BIN_DIR UV_PYTHON_INSTALL_DIR UV_PROJECT_ENVIRONMENT UV_TOOL_BIN_DIR UV_TOOL_DIR FNM_HOME PNPM_HOME PNPM_STORE; do
    if [[ -n "${KEY_IDX[$key]:-}" ]]; then
        val="${VALS[${KEY_IDX[$key]}]}"
        [[ "$val" == /* ]] || val="$ROOT/$val"
        printf -v "$key" '%s' "$val"
        export "${key?}"
    fi
done

# WARN: root relative tool dirs, else PATH and UVE/PNPME resolve outside $ROOT.
root_dir() {
    local dir="$1"
    [[ "$dir" == /* ]] || dir="$ROOT/$dir"
    printf '%s' "$dir"
}

UVE="$(root_dir "${UV_INSTALL_DIR:-}")/uv"
PNPME="$(root_dir "${PNPM_HOME:-}")/bin/pnpm"
export UVE PNPME

append_dir() {
    local dir="$1" suffix="${2:-}"
    [[ -n "$dir" ]] || return 0
    [[ "$dir" == /* ]] || dir="$ROOT/$dir"
    dir="$dir$suffix"
    case ":$PATH:" in
        *":$dir:"*) ;;
        *) PATH="$PATH:$dir" ;;
    esac
}
append_dir "${FNM_HOME:-}" "/aliases/default/bin"
append_dir "${FNM_HOME:-}"
append_dir "${UV_PYTHON_BIN_DIR:-}"
append_dir "${UV_INSTALL_DIR:-}"
append_dir "${PNPM_HOME:-}" "/bin"
export PATH
