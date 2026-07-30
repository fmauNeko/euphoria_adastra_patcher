from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TypeAlias


JsonValue: TypeAlias = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)


@dataclass(frozen=True, slots=True)
class DocumentError(Exception):
    """A documentation source file that cannot be rendered safely."""

    message: str

    def __str__(self) -> str:
        return self.message


@dataclass(frozen=True, slots=True)
class BaselineFile:
    path: str
    sha256: str
    size: int


@dataclass(frozen=True, slots=True)
class BaselineSnapshot:
    pack_name: str
    files: tuple[BaselineFile, ...]


def _relative_path(value: str, field: str, baseline_path: str | Path) -> str:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value:
        raise DocumentError(
            f"baseline {baseline_path}: {field} must be a relative POSIX path: {value!r}",
        )
    return value


def load_baseline(path: str | Path) -> BaselineSnapshot:
    """Parse and validate the JSON baseline used by the generated patch document."""
    baseline_path = Path(path)
    try:
        with baseline_path.open("rb") as handle:
            raw: JsonValue = json.load(handle)
    except json.JSONDecodeError as error:
        raise DocumentError(f"invalid JSON in baseline {baseline_path}: {error}") from error
    if not isinstance(raw, dict):
        raise DocumentError(f"baseline {baseline_path}: must be a JSON object")

    pack_name = raw.get("pack_name")
    files = raw.get("files")
    if not isinstance(pack_name, str) or not pack_name.strip():
        raise DocumentError(f"baseline {baseline_path}: 'pack_name' must be a non-empty string")
    if not isinstance(files, list):
        raise DocumentError(f"baseline {baseline_path}: 'files' must be an array")

    entries: list[BaselineFile] = []
    for index, entry in enumerate(files, start=1):
        if not isinstance(entry, dict):
            raise DocumentError(f"baseline {baseline_path}: file entry {index} must be an object")
        file_path = entry.get("path")
        sha256 = entry.get("sha256")
        size = entry.get("size")
        if not isinstance(file_path, str) or not isinstance(sha256, str) or not isinstance(size, int):
            raise DocumentError(
                f"baseline {baseline_path}: file entry {index} must contain path, sha256, and size",
            )
        entries.append(
            BaselineFile(
                _relative_path(file_path, "file path", baseline_path),
                sha256,
                size,
            ),
        )

    return BaselineSnapshot(pack_name, tuple(sorted(entries, key=lambda entry: entry.path)))
