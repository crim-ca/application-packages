# GDAL application packages

Generated from `gdal --json-usage` (GDAL 3.12) by `generate.py`. IDs are dotted `gdal.<group>.<command>`.
From the repository root, regenerate with `python common/gdal/src/generate.py`.
Install shared test dependencies with `python -m pip install ".[test,gdal]"`, then run
`python -m pytest common/gdal/tests`. The GDAL CLI must also be available locally or through its container wrapper.
Tests check CWL/CLI argument alignment, cwltool validation, and run `gdal.raster.convert`.
