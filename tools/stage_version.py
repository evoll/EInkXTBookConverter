"""Shared stage and package version rules for build and candidate tooling."""
from __future__ import annotations

import re


def stage_build_number(stage: str) -> str:
    """Map a stage to an Android version code, reserving 1000 per major."""
    if not isinstance(stage, str) or not re.fullmatch(r"[1-9]\d*\.(?:0|[1-9]\d{0,2})", stage):
        raise ValueError(f"invalid stage: {stage!r}")
    major, minor = map(int, stage.split("."))
    return str(major * 1000 + minor)


def version_stage(version: str) -> str:
    if not isinstance(version, str) or not version.startswith("0."):
        raise ValueError(f"invalid version: {version!r}")
    stage = version[2:]
    stage_build_number(stage)
    return stage
