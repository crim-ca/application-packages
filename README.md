# Application Package

This repository contains various `Application Package` references for deployment with ADES/EMS such as [Weaver][weaver].

Some packages are also available directly from within `Weaver` repository [here][weaver-pkg].


[Utilities][utils] are also provided to facilitate updating deployment, execution and application payloads using
cross-references to modified package definitions.

[utils]: https://github.com/fmigneault/script-utils
[weaver]: https://github.com/crim-ca/weaver
[weaver-pkg]: https://github.com/crim-ca/weaver/tree/master/tests/functional/application-packages

## Dependencies and module images

The root `pyproject.toml` is the authoritative Python dependency configuration. Named extras select each module's
runtime dependencies and `test` adds the shared test tooling. For example, from the repository root in the `ogc`
conda environment:

```shell
python -m pip install ".[test,rasterio]"
python -m pytest -q common/rasterio/tests
```

Select multiple extras to work on several modules, for example `".[test,rasterio,xclim]"`. Modules relying on
native tools or prebuilt images have empty Python extras. Install their native tools separately or use their
container images. System dependencies remain in each module's `src/apt-packages.txt` where applicable.
Per-app project metadata can remain with the app, but shared Python dependency declarations belong in the root file.

Docker builds use the repository root as the context so they can install the same extras as local development and CI:

```shell
docker build -t ghcr.io/crim-ca/app-pkg-rasterio:1.4.3 -f common/rasterio/src/Dockerfile .
```

Use the corresponding Dockerfile and CWL image tag for other modules. Dockerfiles copy only the central project
metadata and the module files they need, not the entire repository. Update dependencies in `pyproject.toml`, not
in the workflow or Dockerfile.

## Deployable process metadata

Run `python scripts/make_deploy.py common/gdal/src/raster/convert/gdal.raster.convert.cwl` to generate a deployment
payload. The process description combines the module block tags and per-tool references with the CWL inputs,
outputs and media types. Process, input and output metadata use the Part 5 profile relation
`https://www.opengis.net/def/profile` with a role and a profile URI. Generic-profile parameter links are added only
for explicitly verified bindings. Other candidate generic profiles and openEO references are related links, not
claims of conformance.

The existing tool mappings include provisional process-type identifiers and a climate concept not present in the
generic profiles register. Their names are retained as discovery keywords rather than invented Part 5 profiles.
Existing process-type metadata links remain for compatibility, but are not Part 5 profile links.
I/O data types are added when supported by a registered type, an unambiguous CWL scalar or file format, or an
explicit profile binding. The registered generic vocabulary currently has no multidimensional climate data type,
so those file inputs and outputs are not assigned an invented one. Do not infer multidimensional data types or
parameter bindings from a filename alone. Some referenced profile URIs are provisional and may not yet resolve.

## Building Blocks register and viewer

`scripts/make_bblocks.py` generates one Building Block per module (`common/<module>/bblocks/<module>/`) and the
root `bblocks-config.yaml`. The `process-bblocks.yml` workflow runs the
[bblocks-postprocess](https://github.com/opengeospatial/bblocks-postprocess) pipeline with `items_dir: common` and
publishes the register and viewer on GitHub Pages (enable Pages with source "GitHub Actions").
`pr-check.yml` validates pull requests. Run locally with `scripts/build.sh`, then `scripts/view.sh` (http://localhost:9090).
