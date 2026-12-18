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

## Building Blocks register and viewer

`scripts/make_bblocks.py` generates one Building Block per module (`common/<module>/bblocks/<module>/`) and the
root `bblocks-config.yaml`. The `process-bblocks.yml` workflow runs the
[bblocks-postprocess](https://github.com/opengeospatial/bblocks-postprocess) pipeline with `items_dir: common` and
publishes the register and viewer on GitHub Pages (enable Pages with source "GitHub Actions").
`pr-check.yml` validates pull requests. Run locally with `scripts/build.sh`, then `scripts/view.sh` (http://localhost:9090).
