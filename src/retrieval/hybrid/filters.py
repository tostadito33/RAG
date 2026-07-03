from __future__ import annotations

from typing import Any

SUPPORTED_FILTERS = {"document_id", "source_file", "security_level_id", "chunking_version"}


def build_filters(
    *,
    document_id: str | None = None,
    source_file: str | None = None,
    security_level_id: int | None = None,
    chunking_version: str | None = None,
) -> dict[str, Any]:
    filters: dict[str, Any] = {}
    if document_id:
        filters["document_id"] = document_id
    if source_file:
        filters["source_file"] = source_file
    if security_level_id is not None:
        filters["security_level_id"] = security_level_id
    if chunking_version:
        filters["chunking_version"] = chunking_version
    return filters


def pre_filters(filters: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in filters.items() if key in SUPPORTED_FILTERS and value is not None}


def apply_post_filters(results: list[dict[str, Any]], filters: dict[str, Any], max_security_level: int | None = None) -> list[dict[str, Any]]:
    output = []
    for result in results:
        metadata = result.get("metadata") or {}
        if max_security_level is not None:
            security_level_id = metadata.get("security_level_id")
            if security_level_id is None:
                continue
            if int(security_level_id) > max_security_level:
                continue
        if not _matches(metadata, result, filters):
            continue
        output.append(result)
    return output


def _matches(metadata: dict[str, Any], result: dict[str, Any], filters: dict[str, Any]) -> bool:
    for key, expected in filters.items():
        value = result.get(key)
        if value is None:
            value = metadata.get(key)
        if expected is not None and value != expected:
            if isinstance(expected, (list, tuple, set)):
                if value not in expected:
                    return False
            else:
                return False
    return True


def add_security_pre_filter(filters: dict[str, Any], max_security_level: int | None) -> dict[str, Any]:
    output = dict(filters)
    if max_security_level is None:
        return output
    if max_security_level < 0:
        output["security_level_id"] = []
    else:
        output["security_level_id"] = list(range(0, max_security_level + 1))
    return output
