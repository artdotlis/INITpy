<!--
SPDX-FileCopyrightText: 2026 Artur Lissin

SPDX-License-Identifier: CC0-1.0
-->

## v2026.12.1 (2026-12-11)

### Fix

- **scaffolder**: survive windows line endings and hostile metadata
- **ci**: satisfy the container guard and reuse encoding lookup

## v2026.12.0 (2026-12-11)

### Feat

- **docs**: add accessibility toolbar and imprint page
- **scaffolder**: select the cloned ref via SCAF_REF
- **scaffolder**: make copyright optional and stepwise per license

### Fix

- **release**: anchor the changelog on the version tag it needs
- **scaffolder**: sync package.env template version pins

### Refactor

- **docs**: resolve footer copyright year at build time
- **docs**: bundle theme css and render a11y widget as a vue component

## v2026.11.0 (2026-11-29)

### Feat

- **scaffolder**: prompt for package name and validate project name
- **scaffolder**: prompt for package name and validate project name
- **docs**: type-check the VitePress theme with TypeScript 7.1
- **docs**: pick sidebar icon+tone as one preset
- **docs**: add icon library with tone per icon
- **docs**: use Phosphor icons for the VitePress sidebar
- **scaffolder**: add no-monorepo single-package mode
- **scaffolder**: prune empty lefthook jobs and set user license in licenses.sh
- add use_docs opt-out to strip all Vitepress docs wiring
- **scaffolder**: scope commitizen version_files to new package
- drop production docker from scaffolded projects
- **scaffolder**: set COPYRIGHT from user input in new projects
- **scaffolder**: run scaffolder in the production container
- **scaffolder**: wire single-package tests in scaffolded projects
- add project dependencies lock
- move run_cli to main
- refactor license config, SPDX stripping, and CLI validation
- restructure into scaffold sub-package and extract shared utilities
- rename pkg1 to scaffolder and add project automation scripts

### Fix

- **scaffolder**: drop stray param from com recipe
- **scaffolder**: exclude **pycache** from lint_env reverse scan
- **scaffolder**: close lint_env loop for Python-only layout
- **build**: pin .python-version to the project Python
- **build**: skip Node tooling for py-only prepare
- **scaffolder**: reference single compose in devcontainer config
- **scaffolder**: support legacy production Dockerfile layout
- correct pnpm home installation
- **scaffolder**: mirror lint and typecheck fixes in templates
- **bump**: anchor changelogs safely and refuse empty releases
- **bump**: detect semver versions and migrate them to calver
- **bump**: fetch tags before computing next calver version
- **lint**: make license checks robust to optional files and drift
- close the lint gate and align templates with the repo
- **scaffolder**: sync docs and workspace templates with current deps
- point pip symlink at the installed pip version
- sidebar icons during navigation
- add missing exclude to lefthook template
- **shared_utils**: drop dead LICENSES entry from .dockerignore
- **scaffolder**: retarget coverage config at new package
- **scaffolder**: harden docs Makefile target removal
- restore docs output path, fix embeds, and clean dead configuration
- correct node installation
- correct env replacement
- **shared-utils**: set local git identity for scaffold init commit
- **scaffolder**: only rewrite project version in set_version
- **make**: correct run-lock target name typo
- **shellcheck**: move SC2294 from global to per-line disable in wrap.sh
- **shell**: quote lefthook vars and enable set -a for env export
- remove packages import
- correct pyptoject keys
- correct project scaffolding

### Refactor

- **scaffolder**: harden lint_env shell and add parse test
- **scaffolder**: derive docs from monorepo choice
- **justfile**: expand set shell to multiline and sync template
- **justfile**: rename dev to prepare and add component dispatch
- **scaffolder**: drop the unused justfile license template
- **docs**: use vite aliases for theme imports
- move prod Dockerfile to configs/docker and tighten linting
- tighten docstrings, guard paths, remove redundancy
- **scaffolder**: emit config files from whole-file jinja templates
- change docker build path
- move update to prepare step
- **compose**: rename deploy service to scaffolder
- idle containers with sleep infinity
- simplify **init**.py and reorganize shared_utils subpackages
- split monolithic files helpers into focused modules
- drop redundant exists() guards and tidy clone target cleanup
- **scaffolder**: drop redundant file-existence guards
- move structure-agnostic file utils into shared_utils
- add prettier config and wire it into lefthook
- convert docs config to TypeScript and restructure
- restructure deploy/user.sh and fix shellcheck warnings
- consolidate tests and docs recipes into dev
- **scaffolder**: extract ScaffoldArgs and add reuse toggle
- **tests**: hoist in-function imports to module top
- restructure scaffold, shared_utils, and CLI
- replace Makefile CI logic with lefthook hooks
- simplify project structure and dependencies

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
