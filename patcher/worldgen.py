from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from patcher.engine import OpError, _TextDocument, _insert_after, _read_document, _write_document
from patcher.manifest import GenerateWorldFoldersOp, RemapDimensionPropertiesOp


_OVERWORLD_DEFINE: Final = "#define OVERWORLD"
_WRAPPER_SUFFIXES: Final = frozenset({".vsh", ".fsh", ".csh"})
_DIMENSION_DEFINE: Final = re.compile(r"^DIM_ADASTRA_[A-Z0-9_]+$")
_MODERN_VERSION_GUARD: Final = "#if MC_VERSION > 10710"
_LEGACY_BRANCH: Final = "#else"
_END_PROPERTY: Final = "dimension.world1="
_REMAP_BANNER: Final = (
    "#---------------------------------------------------------------------------------------------------------------------",
    "# Ad Astra custom dimension mappings",
    "#---------------------------------------------------------------------------------------------------------------------",
)


@dataclass(frozen=True, slots=True)
class _WorldSource:
    path: Path
    contains_overworld_define: bool


def _single_line_index(lines: list[str], expected: str, op_id: str) -> int:
    indices = [index for index, line in enumerate(lines) if line == expected]
    if len(indices) != 1:
        raise OpError(
            op_id,
            f"expected one {expected!r} line in dimension.properties; found {len(indices)}",
        )
    return indices[0]


def _validated_world_sources(
    pack_root: Path,
    op: GenerateWorldFoldersOp,
) -> tuple[Path, tuple[_WorldSource, ...]]:
    source_root = pack_root / op.source_folder
    if not source_root.is_dir():
        raise OpError(op.id, f"source folder does not exist: {op.source_folder}")

    source_files = tuple(sorted(source_root.iterdir(), key=lambda path: path.name))
    invalid_entries = tuple(path for path in source_files if not path.is_file())
    if invalid_entries:
        names = ", ".join(path.name for path in invalid_entries)
        raise OpError(op.id, f"source folder contains non-file entries: {names}")

    for folder, defines in sorted(op.folders.items()):
        if len(defines) != 1 or _DIMENSION_DEFINE.fullmatch(defines[0]) is None:
            raise OpError(
                op.id,
                f"folder {folder!r} must declare exactly one DIM_ADASTRA_* marker",
            )

        destination_root = source_root.parent / folder
        if destination_root.exists():
            raise OpError(op.id, f"generated folder already exists: {destination_root.as_posix()}")

    validated_sources: list[_WorldSource] = []
    for source in source_files:
        document = _read_document(source, op.id)
        anchor_count = document.text.splitlines().count(_OVERWORLD_DEFINE)

        if source.suffix in _WRAPPER_SUFFIXES and anchor_count != 1:
            raise OpError(
                op.id,
                f"wrapper {source.as_posix()} must contain one {_OVERWORLD_DEFINE!r} line; "
                f"found {anchor_count}",
            )
        if anchor_count > 1:
            raise OpError(
                op.id,
                f"source {source.as_posix()} contains {_OVERWORLD_DEFINE!r} {anchor_count} times",
            )
        validated_sources.append(_WorldSource(source, anchor_count == 1))

    return source_root, tuple(validated_sources)


def validate_generate_world_folders(pack_root: Path, op: GenerateWorldFoldersOp) -> None:
    _validated_world_sources(pack_root, op)


def generate_world_folders(pack_root: Path, op: GenerateWorldFoldersOp) -> None:
    source_root, source_files = _validated_world_sources(pack_root, op)
    for folder, defines in sorted(op.folders.items()):
        destination_root = source_root.parent / folder
        destination_root.mkdir(parents=True)
        marker_lines = f"#define ADASTRA_PRESET 1\n#define {defines[0]} 1"

        for source in source_files:
            destination = destination_root / source.path.name
            shutil.copyfile(source.path, destination)
            if source.contains_overworld_define:
                document = _read_document(destination, op.id)
                _write_document(
                    document,
                    _insert_after(document.text, _OVERWORLD_DEFINE, marker_lines),
                )


def _remap_dimension_properties_update(
    pack_root: Path,
    op: RemapDimensionPropertiesOp,
) -> tuple[_TextDocument, str]:
    target = pack_root / op.target
    if not target.is_file():
        raise OpError(op.id, f"target does not exist: {op.target}")

    document = _read_document(target, op.id)
    lines = document.text.splitlines()
    modern_guard_index = _single_line_index(lines, _MODERN_VERSION_GUARD, op.id)
    legacy_branch_index = _single_line_index(lines, _LEGACY_BRANCH, op.id)
    if legacy_branch_index <= modern_guard_index:
        raise OpError(op.id, "legacy #else must follow the modern MC_VERSION branch")

    remove_ids = set(op.remove_ids)
    if len(remove_ids) != len(op.remove_ids):
        raise OpError(op.id, "remove_ids must not contain duplicates")
    found_counts = dict.fromkeys(remove_ids, 0)
    modern_lines = lines[modern_guard_index + 1 : legacy_branch_index]
    rewritten: list[str] = []
    line_index = 0
    while line_index < len(modern_lines):
        line = modern_lines[line_index]
        continued = line.rstrip().endswith("\\")
        body = line.rstrip()[:-1].rstrip() if continued else line
        tokens = body.split()
        matched = [token for token in tokens if token in remove_ids]
        if not matched:
            rewritten.append(line)
            line_index += 1
            continue

        for dimension_id in matched:
            found_counts[dimension_id] += 1
        remaining = [token for token in tokens if token not in remove_ids]
        if remaining:
            indentation = body[: len(body) - len(body.lstrip())]
            suffix = " \\" if continued else ""
            rewritten.append(f"{indentation}{' '.join(remaining)}{suffix}")
            line_index += 1
            continue

        if not continued:
            raise OpError(op.id, f"removed-id line is not a continuation: {line!r}")
        paired_index = line_index + 1
        if paired_index >= len(modern_lines) or modern_lines[paired_index].strip() != "\\":
            raise OpError(op.id, f"removed-id line lacks its paired continuation: {line!r}")
        line_index += 2

    invalid_counts = {
        dimension_id: count for dimension_id, count in found_counts.items() if count != 1
    }
    if invalid_counts:
        details = ", ".join(
            f"{dimension_id}={count}" for dimension_id, count in sorted(invalid_counts.items())
        )
        raise OpError(op.id, f"remove_ids must each occur once in the modern branch: {details}")

    end_starts = [index for index, line in enumerate(rewritten) if line.startswith(_END_PROPERTY)]
    if len(end_starts) != 1:
        raise OpError(op.id, f"expected one modern {_END_PROPERTY!r} group; found {len(end_starts)}")
    end_index = end_starts[0]
    while rewritten[end_index].rstrip().endswith("\\"):
        end_index += 1
        if end_index >= len(rewritten):
            raise OpError(op.id, "unterminated modern dimension.world1 continuation group")

    if not op.add_lines or any("\n" in line or not line.strip() for line in op.add_lines):
        raise OpError(op.id, "add_lines must contain non-empty individual lines")
    duplicate_lines = [line for line in op.add_lines if line in rewritten]
    if duplicate_lines:
        raise OpError(op.id, f"dimension mapping already exists: {duplicate_lines[0]}")

    insertion = ["", *_REMAP_BANNER, *op.add_lines]
    rewritten[end_index + 1 : end_index + 1] = insertion
    updated_lines = [
        *lines[: modern_guard_index + 1],
        *rewritten,
        *lines[legacy_branch_index:],
    ]
    return document, "\n".join(updated_lines)


def validate_remap_dimension_properties(pack_root: Path, op: RemapDimensionPropertiesOp) -> None:
    _remap_dimension_properties_update(pack_root, op)


def remap_dimension_properties(pack_root: Path, op: RemapDimensionPropertiesOp) -> None:
    document, updated = _remap_dimension_properties_update(pack_root, op)
    _write_document(document, updated)
