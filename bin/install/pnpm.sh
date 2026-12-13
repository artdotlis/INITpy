#!/bin/bash

# SPDX-FileCopyrightText: 2026 Artur Lissin
#
# SPDX-License-Identifier: Unlicense

set -euo pipefail

ROOT="$(dirname "$(realpath "$0")")/../.."
set -a

source "$ROOT/bin/install/env.sh"

if [[ ! -d "$ROOT/$FNM_HOME" ]]; then
    echo "Installing fnm to $ROOT/$FNM_HOME ..."
    mkdir -p "$ROOT/$FNM_HOME"
    curl -fsSL https://fnm.vercel.app/install | bash -s -- --install-dir "$ROOT/$FNM_HOME" --skip-shell
fi

if ! command -v node &>/dev/null; then
    echo "Installing Node.js $NODE_VERSION ..."
    fnm --fnm-dir "$ROOT/$FNM_HOME" install "$NODE_VERSION"
    fnm --fnm-dir "$ROOT/$FNM_HOME" default "$NODE_VERSION"
fi

if [[ ! -d "$ROOT/$PNPM_HOME/bin" ]]; then
    curl -fsSL https://get.pnpm.io/install.sh | env PNPM_VERSION="$PNPM_VERSION" PNPM_HOME="$ROOT/$PNPM_HOME" sh -
fi

set +a
