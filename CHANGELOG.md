<!--
SPDX-FileCopyrightText: 2026 Artur Lissin

SPDX-License-Identifier: CC0-1.0
-->

## v2026.12.7 (2026-12-23)

### Fix

- reject project names escaping the output dir in the prompt
- harden scaffolder failure handling and target validation

## v2026.12.6 (2026-12-20)

### Fix

- contain tool envs and repair silent lint hook failures

## v2026.12.5 (2026-12-13)

### Feat

- **scaffolder**: seed generated projects with calver version

### Fix

- **install**: resolve node tooling paths against the repo root

## v2026.12.4 (2026-12-13)

### Fix

- **scaffolder**: skip docs tooling when docs are not scaffolded

## v2026.12.3 (2026-12-13)

### Fix

- **scaffolder**: drop docs deps from the pnpm workspace without docs

## v2026.12.2 (2026-12-12)

### Feat

- **scaffolder**: ask for docs and show the host path
- **scaffolder**: print host folder instead of container mount

## v2026.12.1 (2026-12-11)

## v2026.12.0 (2026-12-11)

### Feat

- add scaffold system

## v0.11.0 (2026-10-02)

### Feat

- remove AI commit generation and simplify commit process

### Refactor

- update prompt logic

## v0.10.0 (2026-08-04)

### Feat

- update devcontainer and makefile to use agent service instead of ollama

### Fix

- add correct build steps

## v0.9.4 (2026-07-10)

### Refactor

- correct docker production deployment

## v0.9.3 (2026-07-07)

### Fix

- **lint**: harden lint scripts with improved error handling and fallbacks

## v0.9.2 (2026-07-06)

### Fix

- improve bin shell scripts

## v0.9.1 (2026-07-03)

### Fix

- centralize doc license headers in reuse.toml and update lint config

## v0.9.0 (2026-07-03)

### Feat

- **docs**: migrate documentation to monorepo package structure and integrate pnpm

## v0.8.1 (2026-07-01)

### Fix

- correct whitelist use in vulture
- only check python inside packages

## v0.8.0 (2026-05-22)

### Feat

- **prompt**: add mandatory security check for potential secrets
- **lint**: expand docker env var detection and add package-level reverse checks
- change home to home_main
- remove socket env var
- move to new structure

### Fix

- **lint**: allow digits in environment variable names
- remove redundant step

### Refactor

- move to pyrefly and update project
- **makefile**: swap order of prompt and git diff concatenation
- **lint**: implement reuse-compliant licensing and restructure prompt
- **lint**: move git add command to license lint script
- update prompt generation in makefile
- **config**: move ollama_model default to Makefile and clean .env

## v0.7.0 (2025-10-07)

### Feat

- **devcontainer**: add Ollama integration and update build scripts

### Fix

- correct default dependencies
- correct vulture path

### Refactor

- **makefile**: refactor commit generation logic to use conditional curl checks
- add empty default uv groups
- update dependencies

## v0.6.0 (2025-09-22)

### Feat

- move to uv from poetry

### Fix

- correct makefile
- correct make runAct
- correct bump procedure
- correct version detection
- improve Makefile

### Refactor

- change venv command
- improve uv setup
- improve uv execution
- simplify uf utilization
- remove redundant requirement
- add "relocatable" uv
- move python versions to local folder
- change start procedure
- improve docs
- change output
- add success output

## v0.5.1 (2025-01-17)

### Fix

- add missing self to workflow

## v0.5.0 (2025-01-17)

### Feat

- group lefthook jobs

### Fix

- improve lefthook usage and remove deprecated pyproject.toml elements

### Refactor

- clean changelog

## v0.4.1 (2025-01-16)

### Fix

- simplify main workflow
- change to normal pip install for windows
- add correct path for req
- add requirements to mac and win tests
- add test requirements to mac and win tests
- readd coverage path config
- correct coverage source

## v0.4.0 (2025-01-16)

### Feat

- add tox to lefthook

## v0.3.2 (2025-01-15)

### Fix

- remove shell spawning

## v0.3.1 (2025-01-15)

### Fix

- move to pep621 as version provider
- add missing dependencies to github main workflow
- correct fail statement in makefile

## v0.3.0 (2025-01-15)

### Feat

- remove radon
- remove customization for vscode
- first step to lefthook

### Refactor

- correct pyenv version in readme

## v0.2.0 (2023-11-22)

### Feat

- clean changelog for new version

### Refactor

- change gitignore

## v0.1.0 (2023-05-24)

### Feat

- create v0.1.0-rc.2 release
- prepare for rc2
- Create v0.1.0-rc.1 release
