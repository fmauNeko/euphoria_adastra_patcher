"""Strict, typed loading for the patcher's TOML operation manifest."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Final, Literal, TypeAlias, assert_never


@dataclass(frozen=True, slots=True)
class ManifestError(Exception):
    """An invalid manifest or manifest operation."""

    message: str

    def __str__(self) -> str:
        return self.message


ReplaceOnceType: TypeAlias = Literal["replace_once"]
InsertAfterType: TypeAlias = Literal["insert_after"]
CreateFileType: TypeAlias = Literal["create_file"]
GenerateWorldFoldersType: TypeAlias = Literal["generate_world_folders"]
RemapDimensionPropertiesType: TypeAlias = Literal["remap_dimension_properties"]


@dataclass(frozen=True, slots=True)
class ReplaceOnceOp:
    id: str
    type: ReplaceOnceType
    target: str
    rationale: str
    science_ref: str
    anchor: str
    replacement: str


@dataclass(frozen=True, slots=True)
class InsertAfterOp:
    id: str
    type: InsertAfterType
    target: str
    rationale: str
    science_ref: str
    anchor: str
    insertion: str


@dataclass(frozen=True, slots=True)
class CreateFileOp:
    id: str
    type: CreateFileType
    target: str
    rationale: str
    science_ref: str
    content: str


@dataclass(frozen=True, slots=True)
class GenerateWorldFoldersOp:
    id: str
    type: GenerateWorldFoldersType
    target: str
    rationale: str
    science_ref: str
    folders: dict[str, list[str]]
    source_folder: str


@dataclass(frozen=True, slots=True)
class RemapDimensionPropertiesOp:
    id: str
    type: RemapDimensionPropertiesType
    target: str
    rationale: str
    science_ref: str
    remove_ids: list[str]
    add_lines: list[str]


ManifestOp: TypeAlias = (
    ReplaceOnceOp
    | InsertAfterOp
    | CreateFileOp
    | GenerateWorldFoldersOp
    | RemapDimensionPropertiesOp
)


@dataclass(frozen=True, slots=True)
class Manifest:
    """Operations in manifest order with id-based lookup."""

    ops: tuple[ManifestOp, ...]

    @property
    def by_id(self) -> Mapping[str, ManifestOp]:
        return MappingProxyType({op.id: op for op in self.ops})

    def __getitem__(self, op_id: str) -> ManifestOp:
        return self.by_id[op_id]


class _OpKind(StrEnum):
    REPLACE_ONCE = "replace_once"
    INSERT_AFTER = "insert_after"
    CREATE_FILE = "create_file"
    GENERATE_WORLD_FOLDERS = "generate_world_folders"
    REMAP_DIMENSION_PROPERTIES = "remap_dimension_properties"


_BASE_FIELDS: Final = frozenset(
    {"id", "type", "target", "rationale", "science_ref"},
)
_ALLOWED_FIELDS: Final = MappingProxyType(
    {
        "replace_once": _BASE_FIELDS | {"anchor", "replacement"},
        "insert_after": _BASE_FIELDS | {"anchor", "insertion"},
        "create_file": _BASE_FIELDS | {"content"},
        "generate_world_folders": _BASE_FIELDS | {"folders", "source_folder"},
        "remap_dimension_properties": _BASE_FIELDS | {"remove_ids", "add_lines"},
    },
)
_ID_PATTERN: Final = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

TomlValue: TypeAlias = str | int | float | bool | list["TomlValue"] | dict[str, "TomlValue"]
TomlTable: TypeAlias = dict[str, TomlValue]


def _op_id(raw: TomlTable, index: int) -> str:
    value = raw.get("id", f"<op-{index}>")
    if not isinstance(value, str) or not _ID_PATTERN.fullmatch(value):
        raise ManifestError(
            f"op {value!r}: id must be kebab-case lowercase letters, digits, and hyphens",
        )
    return value


def _string(raw: TomlTable, field: str, op_id: str) -> str:
    value = raw.get(field)
    if not isinstance(value, str):
        raise ManifestError(f"op {op_id!r}: required field {field!r} must be a string")
    return value


def _nonempty_string(raw: TomlTable, field: str, op_id: str) -> str:
    value = _string(raw, field, op_id)
    if not value.strip():
        raise ManifestError(f"op {op_id!r}: field {field!r} must be non-empty")
    return value


def _relative_path(value: str, field: str, op_id: str) -> str:
    path = PurePosixPath(value)
    if not value or path == PurePosixPath(".") or path.is_absolute() or ".." in path.parts:
        raise ManifestError(
            f"op {op_id!r}: {field!r} must be a non-empty relative POSIX path without '..'",
        )
    return value


def _string_list(raw: TomlTable, field: str, op_id: str) -> list[str]:
    value = raw.get(field)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ManifestError(f"op {op_id!r}: field {field!r} must be a list of strings")
    return list(value)


def _folders(raw: TomlTable, op_id: str) -> dict[str, list[str]]:
    value = raw.get("folders")
    if not isinstance(value, dict):
        raise ManifestError(f"op {op_id!r}: field 'folders' must be a table of string lists")
    folders: dict[str, list[str]] = {}
    for folder, defines in value.items():
        if not isinstance(defines, list) or not all(
            isinstance(define, str) for define in defines
        ):
            raise ManifestError(
                f"op {op_id!r}: folder {folder!r} must map to a list of strings",
            )
        _relative_path(folder, "folders key", op_id)
        folders[folder] = list(defines)
    return folders


def _kind(raw: TomlTable, op_id: str) -> _OpKind:
    value = _string(raw, "type", op_id)
    try:
        return _OpKind(value)
    except ValueError as error:
        raise ManifestError(f"op {op_id!r}: unknown type {value!r}") from error


def _parse_op(raw: TomlTable, index: int) -> ManifestOp:
    op_id = _op_id(raw, index)
    kind = _kind(raw, op_id)
    unknown = sorted(set(raw) - _ALLOWED_FIELDS[kind.value])
    if unknown:
        raise ManifestError(f"op {op_id!r}: unknown field(s): {', '.join(unknown)}")
    target = _relative_path(_string(raw, "target", op_id), "target", op_id)
    rationale = _nonempty_string(raw, "rationale", op_id)
    science_ref = _nonempty_string(raw, "science_ref", op_id)

    match kind:
        case _OpKind.REPLACE_ONCE:
            return ReplaceOnceOp(
                op_id,
                "replace_once",
                target,
                rationale,
                science_ref,
                _nonempty_string(raw, "anchor", op_id),
                _string(raw, "replacement", op_id),
            )
        case _OpKind.INSERT_AFTER:
            return InsertAfterOp(
                op_id,
                "insert_after",
                target,
                rationale,
                science_ref,
                _nonempty_string(raw, "anchor", op_id),
                _string(raw, "insertion", op_id),
            )
        case _OpKind.CREATE_FILE:
            return CreateFileOp(
                op_id,
                "create_file",
                target,
                rationale,
                science_ref,
                _string(raw, "content", op_id),
            )
        case _OpKind.GENERATE_WORLD_FOLDERS:
            return GenerateWorldFoldersOp(
                op_id,
                "generate_world_folders",
                target,
                rationale,
                science_ref,
                _folders(raw, op_id),
                _relative_path(_string(raw, "source_folder", op_id), "source_folder", op_id),
            )
        case _OpKind.REMAP_DIMENSION_PROPERTIES:
            return RemapDimensionPropertiesOp(
                op_id,
                "remap_dimension_properties",
                target,
                rationale,
                science_ref,
                _string_list(raw, "remove_ids", op_id),
                _string_list(raw, "add_lines", op_id),
            )
        case unreachable:
            assert_never(unreachable)


def load_manifest(path: str | Path) -> Manifest:
    """Load and strictly validate a binary-read TOML manifest."""
    manifest_path = Path(path)
    with manifest_path.open("rb") as handle:
        try:
            parsed = tomllib.load(handle)
        except tomllib.TOMLDecodeError as error:
            raise ManifestError(f"invalid TOML in {manifest_path}: {error}") from error

    if not isinstance(parsed, dict):
        raise ManifestError(f"manifest {manifest_path}: root must be a TOML table")
    unknown = sorted(set(parsed) - {"op"})
    if unknown:
        raise ManifestError(
            f"manifest {manifest_path}: unknown top-level field(s): {', '.join(unknown)}",
        )
    raw_ops = parsed.get("op", [])
    if not isinstance(raw_ops, list):
        raise ManifestError(f"manifest {manifest_path}: 'op' must be an array of tables")

    ops: list[ManifestOp] = []
    seen_ids: set[str] = set()
    for index, raw_op in enumerate(raw_ops, start=1):
        if not isinstance(raw_op, dict):
            raise ManifestError(
                f"manifest {manifest_path}: op <op-{index}>: "
                "each operation must be a TOML table",
            )
        op = _parse_op(raw_op, index)
        if op.id in seen_ids:
            raise ManifestError(f"op {op.id!r}: duplicated id")
        seen_ids.add(op.id)
        ops.append(op)
    return Manifest(tuple(ops))
