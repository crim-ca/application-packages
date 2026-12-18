---
name: app-pkg-test
description: Test a module's packages (CLI alignment, cwltool validation, containerised run).
license: Apache-2.0
---

From the repository root in the `ogc` conda env, install `python -m pip install ".[test,<module>]"`,
then run `python -m pytest common/<module>/tests`. Shared Python dependencies belong in root `pyproject.toml`.
Run cwltool with `--no-match-user` when docker cannot map the uid.
Build the module image first if it has a Dockerfile, using the repository root as the build context:
`docker build -t <CWL-image-tag> -f common/<module>/src/Dockerfile .`.
