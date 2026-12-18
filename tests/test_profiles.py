"""
Tests for profile metadata in deployable process descriptions.
"""

import pathlib
import sys

import pytest
import yaml

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from make_deploy import build  # noqa: E402
from process_profiles import (  # noqa: E402
    ACTIVITY_ROLE,
    CONCEPT_ROLE,
    DATA_ROLE,
    GENERIC,
    GENERIC_ROLE,
    GEOPROCESSING,
    PROFILE_REL,
)


@pytest.mark.parametrize(
    ["path", "concept", "generic", "input_name", "input_type", "output_name", "output_type"],
    [
        (
            "common/gdal/src/raster/convert/gdal.raster.convert.cwl",
            "raster-coverage-processing",
            "raster-format-conversion",
            "input",
            "raster",
            "output",
            "raster",
        ),
        (
            "common/whitebox/src/slope/whitebox.slope.cwl",
            "terrain-analysis",
            "terrain-derivative",
            "input_dem_file",
            "elevation-model",
            "output_file_file",
            "raster-single-band",
        ),
        (
            "common/gdal/src/raster/reproject/gdal.raster.reproject.cwl",
            "raster-coverage-processing",
            "raster-reprojection",
            "input",
            "raster",
            "output",
            "raster",
        ),
        (
            "common/whitebox/src/hillshade/whitebox.hillshade.cwl",
            "terrain-analysis",
            "analytical-hillshading",
            "input_dem_file",
            "elevation-model",
            "output_file_file",
            "raster-single-band",
        ),
    ],
)
def test_process_and_io_profiles(path, concept, generic, input_name, input_type, output_name, output_type):
    """
    Tests registered process and explicitly bound input/output profile metadata.
    """
    process = build(ROOT / path)["processDescription"]["process"]
    assert {"role": CONCEPT_ROLE, "href": GENERIC + "concept/" + concept, "rel": PROFILE_REL} in process["metadata"]
    assert {"role": GENERIC_ROLE, "href": GENERIC + "generic-profile/" + generic, "rel": PROFILE_REL} in (
        process["metadata"]
    )
    assert {"role": ACTIVITY_ROLE, "href": GEOPROCESSING, "rel": PROFILE_REL} in process["metadata"]
    for scope, name, data_type in [("inputs", input_name, input_type), ("outputs", output_name, output_type)]:
        metadata = process[scope][name]["metadata"]
        assert {"role": DATA_ROLE, "href": DATA_ROLE + "/" + data_type, "rel": PROFILE_REL} in metadata
        role = GENERIC + "role/generic-" + ("input" if scope == "inputs" else "output")
        assert any(item["role"] == role and item["href"].startswith(GENERIC + "generic-profile/" + generic + "/")
                   for item in metadata)
    assert process["keywords"]
    assert all("weaver" not in str(item).lower() for item in process["metadata"])


def test_candidate_references_are_not_asserted_as_conformance():
    """
    Tests that unverified profile mappings remain discovery links rather than conformance claims.
    """
    process = build(ROOT / "common/rasterio/src/info/rasterio.info.cwl")["processDescription"]["process"]
    assert {"rel": "related", "href": GENERIC + "generic-profile/raster-extent"} in process["metadata"]
    assert not any(
        item.get("href") == GENERIC + "generic-profile/raster-extent" and item["rel"] == PROFILE_REL
        for item in process["metadata"]
    )
    assert "raster-processing" in process["keywords"]


def test_unpublished_climate_concept_is_a_keyword():
    """
    Tests that provisional climate concepts do not become fabricated profile URIs.
    """
    process = build(ROOT / "common/xclim/src/tg_mean/xclim.TG_MEAN.cwl")["processDescription"]["process"]
    assert "climate-data-processing" in process["keywords"]
    assert not any("concept/climate-data-processing" in item["href"] for item in process["metadata"])
    assert "formats" in process["inputs"]["input"]
    assert "metadata" in process["inputs"]["freq"]


def test_point_cloud_type_is_preserved_in_deploy_payload():
    """
    Tests that point-cloud inputs retain both their data type and media types.
    """
    process = build(ROOT / "common/pdal/src/translate/pdal.translate.cwl")["processDescription"]["process"]
    assert {"role": DATA_ROLE, "href": DATA_ROLE + "/point-cloud", "rel": PROFILE_REL} in (
        process["inputs"]["input"]["metadata"]
    )
    assert "application/vnd.las" in {item["mediaType"] for item in process["inputs"]["input"]["formats"]}


def test_specific_registered_activity_type():
    """
    Tests the registered slope activity and its broader geoprocessing type.
    """
    process = build(ROOT / "common/whitebox/src/slope/whitebox.slope.cwl")["processDescription"]["process"]
    assert {
        "role": ACTIVITY_ROLE,
        "href": "https://w3id.org/ogc/ospd/activity-type/slope",
        "rel": PROFILE_REL,
    } in process["metadata"]
    assert {"role": ACTIVITY_ROLE, "href": GEOPROCESSING, "rel": PROFILE_REL} in process["metadata"]


def test_gdal_raster_input_with_netcdf_has_raster_type():
    """
    Tests raster inputs with multiple supported encodings, including netCDF.
    """
    process = build(ROOT / "common/gdal/src/raster/info/gdal.raster.info.cwl")["processDescription"]["process"]
    assert {"role": DATA_ROLE, "href": DATA_ROLE + "/raster", "rel": PROFILE_REL} in (
        process["inputs"]["input"]["metadata"]
    )
    assert "application/x-netcdf" in {item["mediaType"] for item in process["inputs"]["input"]["formats"]}


@pytest.mark.parametrize(["module"], [[name] for name in (
    "cdo", "gdal", "nco", "pdal", "rasterio", "s2mosaic", "supermorecado", "whitebox", "xclim",
)])
def test_each_tool_has_deployable_discovery_metadata(module):
    """
    Tests that all configured tools retain resolvable metadata and module tags.
    """
    tools_path = ROOT / "common" / module / "bblocks" / module / "tools.yaml"
    tools = yaml.safe_load(tools_path.read_text())
    for identifier, tool in tools.items():
        payload = build(ROOT / "common" / module / "src" / tool["cwl"])
        process = payload["processDescription"]["process"]
        assert process["id"] == tool["processId"], identifier
        assert module in process["keywords"], identifier
        for entry in process["metadata"]:
            if entry.get("rel") == PROFILE_REL:
                assert entry.get("role", "").startswith(("http://", "https://")), identifier
                assert entry["href"].startswith(("http://", "https://")), identifier
