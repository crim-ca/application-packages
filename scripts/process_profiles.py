"""
Translate application block mappings to OGC API - Processes metadata.
"""

import functools
import json
import pathlib

import yaml

ROOT = pathlib.Path(__file__).parent.parent
GENERIC = "https://geolabs.github.io/bblocks-generic-profiles/def/"
PROFILE_REL = "https://www.opengis.net/def/profile"
CONCEPT_ROLE = "http://www.opengis.net/spec/wps/2.0/def/process-profile/concept"
GENERIC_ROLE = "http://www.opengis.net/spec/wps/2.0/def/process-profile/generic"
DATA_ROLE = GENERIC + "data-type"
ACTIVITY_ROLE = "https://w3id.org/ogc/rim/activity-type/ActivityType"
GEOPROCESSING = "https://w3id.org/ogc/rim/geoprocessing/GeoprocessingActivityType"
ACTIVITY_BLOCK = "ogc.model.registered-item.register-item-classes.geoprocessing"
ACTIVITY_TYPES = {
    "gdal.raster.clip": "raster-crop",
    "gdal.raster.convert": "raster-format-conversion",
    "gdal.raster.reproject": "raster-reprojection",
    "whitebox.hillshade": "analytical-hillshading",
    "whitebox.slope": "slope",
}

# Concepts published by the generic profiles register. The existing climate concept is provisional.
CONCEPTS = {
    "point-cloud-processing",
    "raster-coverage-processing",
    "terrain-analysis",
    "vector-geometry-processing",
}
GENERIC_PROFILES = {
    "analytical-hillshading", "binary-spatial-operation", "binary-spatial-predicate", "geometry-buffer",
    "geometry-measure", "point-cloud-rasterization", "point-cloud-thinning", "point-cloud-to-features",
    "radiometric-index", "raster-band-math", "raster-crop", "raster-extent", "raster-format-conversion",
    "raster-reprojection", "terrain-derivative", "unary-geometry-operation", "unary-spatial-predicate",
}

# Bindings refer to the profile's actual parameter definitions, not merely similarly named parameters.
BINDINGS = {
    "gdal.raster.convert": {
        "inputs": {
            "input": ("raster-format-conversion", "raster", "raster"),
            "output_format": ("raster-format-conversion", "targetFormat", "string"),
        },
        "outputs": {"output": ("raster-format-conversion", "raster", "raster")},
    },
    "gdal.raster.reproject": {
        "inputs": {
            "input": ("raster-reprojection", "raster", "raster"),
            "dst_crs": ("raster-reprojection", "targetCRS", "string"),
        },
        "outputs": {"output": ("raster-reprojection", "raster", "raster")},
    },
    "gdal.raster.clip": {
        "inputs": {
            "input": ("raster-crop", "raster", "raster"),
            "bbox": ("raster-crop", "areaOfInterest", "bounding-box"),
        },
        "outputs": {"output": ("raster-crop", "raster", "raster")},
    },
    "whitebox.slope": {
        "inputs": {"input_dem_file": ("terrain-derivative", "elevation", "elevation-model")},
        "outputs": {"output_file_file": ("terrain-derivative", "result", "raster-single-band")},
    },
    "whitebox.aspect": {
        "inputs": {"input_dem_file": ("terrain-derivative", "elevation", "elevation-model")},
        "outputs": {"output_file_file": ("terrain-derivative", "result", "raster-single-band")},
    },
    "whitebox.hillshade": {
        "inputs": {
            "input_dem_file": ("analytical-hillshading", "elevation", "elevation-model"),
            "azimuth_degrees": ("analytical-hillshading", "azimuth", "number"),
            "altitude_degrees": ("analytical-hillshading", "altitude", "number"),
        },
        "outputs": {"output_file_file": ("analytical-hillshading", "result", "raster-single-band")},
    },
}


@functools.lru_cache(maxsize=None)
def module_mapping(module: str) -> tuple[dict, list[str]]:
    """
    Load per-tool mappings and block tags once for each module.
    """
    directory = ROOT / "common" / module / "bblocks" / module
    with (directory / "tools.yaml").open(encoding="utf-8") as file:
        tools = yaml.safe_load(file)
    with (directory / "bblock.json").open(encoding="utf-8") as file:
        block = json.load(file)
    return tools, block.get("tags", [])


def profile(role: str, href: str) -> dict:
    """
    Create a Part 5 profile link.
    """
    return {"role": role, "href": href, "rel": PROFILE_REL}


def metadata_for_process(cwl: dict) -> tuple[list[dict], list[str]]:
    """
    Resolve the tool's registered concepts, profiles and activity types.
    """
    identifier = cwl["id"]
    module = identifier.split(".", 1)[0]
    directory = ROOT / "common" / module / "bblocks" / module
    if not directory.is_dir():
        return [], []
    tools, tags = module_mapping(module)
    if identifier not in tools:
        raise ValueError(f"No building block tool mapping for {identifier}")
    tool = tools[identifier]
    for scope, bindings in BINDINGS.get(identifier, {}).items():
        for name, (generic, _, _) in bindings.items():
            if name not in cwl[scope]:
                raise ValueError(f"Unknown {scope} binding for {identifier}: {name}")
            if f"generic-profiles.generic-profile.{generic}" not in tool.get("genericProfiles", []):
                raise ValueError(f"Missing generic profile mapping for {identifier}: {generic}")
    metadata = []
    keywords = list(tags)
    for kind, allowed, role, segment in (
        ("concepts", CONCEPTS, CONCEPT_ROLE, "concept"),
        ("genericProfiles", GENERIC_PROFILES, GENERIC_ROLE, "generic-profile"),
    ):
        prefix = f"generic-profiles.{segment}."
        for ref in tool.get(kind, []):
            name = ref.removeprefix(prefix)
            if not ref.startswith(prefix):
                raise ValueError(f"Unexpected {kind} reference for {identifier}: {ref}")
            if name in allowed:
                href = f"{GENERIC}{segment}/{name}"
                verified = (
                    kind == "concepts" and (module != "whitebox" or identifier in BINDINGS)
                    or kind == "genericProfiles" and any(
                        binding[0] == name
                        for bindings in BINDINGS.get(identifier, {}).values()
                        for binding in bindings.values()
                    )
                )
                metadata.append(profile(role, href) if verified else {"rel": "related", "href": href})
            elif kind == "concepts" and name == "climate-data-processing":
                # Unregistered concepts are still useful as search keywords, but are not profile IRIs.
                keywords.append(name)
            else:
                raise ValueError(f"Unregistered {kind} reference for {identifier}: {ref}")
    for ref in tool.get("activityTypes", []):
        if ref != ACTIVITY_BLOCK:
            raise ValueError(f"Unknown activity type reference for {identifier}: {ref}")
        metadata.append(profile(ACTIVITY_ROLE, GEOPROCESSING))
    if identifier in ACTIVITY_TYPES:
        metadata.append(profile(ACTIVITY_ROLE, "https://w3id.org/ogc/ospd/activity-type/" + ACTIVITY_TYPES[identifier]))
    for ref in tool.get("openeoEquivalents", []):
        if not ref.startswith("ogc.openeo."):
            raise ValueError(f"Unexpected openEO reference for {identifier}: {ref}")
        metadata.append({"rel": "related", "href": f"https://www.opengis.net/def/bblocks/{ref}"})
    for ref in tool.get("processTypes", []):
        keywords.append(ref.rsplit("/", 1)[-1])
    return metadata, list(dict.fromkeys(keywords))


def primitive_type(cwl_type: object) -> str | None:
    """
    Resolve an unambiguous scalar CWL type, including optional and array types.
    """
    if isinstance(cwl_type, list):
        types = {primitive_type(item) for item in cwl_type if item != "null"}
        return next(iter(types)) if len(types) == 1 else None
    if isinstance(cwl_type, dict):
        if cwl_type.get("type") == "array":
            return primitive_type(cwl_type.get("items"))
        if cwl_type.get("type") == "enum":
            return "string"
        return primitive_type(cwl_type.get("type"))
    if isinstance(cwl_type, str):
        if cwl_type.endswith("?") or cwl_type.endswith("[]"):
            return primitive_type(cwl_type.removesuffix("?").removesuffix("[]"))
        return {
            "boolean": "boolean", "int": "number", "long": "number", "float": "number", "double": "number",
            "string": "string",
        }.get(cwl_type)
    return None


def io_metadata(cwl_id: str, scope: str, name: str, spec: dict) -> list[dict]:
    """
    Return supported I/O data-type and explicitly bound generic profile links.
    """
    binding = BINDINGS.get(cwl_id, {}).get(scope, {}).get(name)
    data_type = binding[2] if binding else primitive_type(spec.get("type"))
    if not data_type:
        formats = spec.get("format", [])
        formats = [formats] if isinstance(formats, str) else formats or []
        formats = {item.removeprefix("iana:").split(";", 1)[0] for item in formats}
        raster = {"image/tiff", "image/png", "image/jpeg", "image/jp2", "image/webp"}
        point_cloud = {"application/vnd.las", "application/vnd.laszip", "application/x-pdal-text"}
        gdal_raster = cwl_id.startswith("gdal.raster.") and formats <= raster | {"application/x-netcdf"}
        if formats and (formats <= raster or gdal_raster):
            data_type = "raster"
        elif formats and formats <= point_cloud:
            data_type = "point-cloud"
    metadata = [profile(DATA_ROLE, DATA_ROLE + "/" + data_type)] if data_type else []
    if binding:
        generic, parameter, _ = binding
        role = GENERIC + "role/generic-" + ("input" if scope == "inputs" else "output")
        metadata.append(profile(role, f"{GENERIC}generic-profile/{generic}/{scope}/{parameter}"))
    return metadata
