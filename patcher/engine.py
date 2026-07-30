from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from typing import Literal, TypeAlias, assert_never

from patcher.manifest import (
    CreateFileOp,
    GenerateWorldFoldersOp,
    InsertAfterOp,
    Manifest,
    RemapDimensionPropertiesOp,
    ReplaceOnceOp,
)


CheckStatus: TypeAlias = Literal[
    "ok",
    "missing-target",
    "anchor-not-found",
    "anchor-ambiguous",
    "content-mismatch",
]


@dataclass(frozen=True, slots=True)
class OpError(Exception):
    """A manifest operation that cannot be applied safely."""

    op_id: str
    detail: str

    def __str__(self) -> str:
        return f"op {self.op_id!r}: {self.detail}"


@dataclass(frozen=True, slots=True)
class PackError(Exception):
    """An invalid pack or output directory relationship."""

    detail: str

    def __str__(self) -> str:
        return self.detail


@dataclass(frozen=True, slots=True)
class CheckResult:
    """Compatibility status for one manifest operation."""

    op_id: str
    status: CheckStatus
    detail: str | None = None


@dataclass(frozen=True, slots=True)
class CheckReport:
    """Dry-run compatibility results in manifest order."""

    results: tuple[CheckResult, ...]

    @property
    def all_ok(self) -> bool:
        return all(result.status == "ok" for result in self.results)


@dataclass(frozen=True, slots=True)
class _TextDocument:
    path: Path
    text: str
    line_ending: str
    had_trailing_newline: bool


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _read_document(path: Path, op_id: str) -> _TextDocument:
    raw = path.read_bytes()
    crlf_count = raw.count(b"\r\n")
    bare_lf_count = raw.count(b"\n") - crlf_count
    line_ending = "\r\n" if crlf_count > bare_lf_count else "\n"
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise OpError(op_id, f"target {path.as_posix()} is not valid UTF-8: {error}") from error
    return _TextDocument(
        path,
        _normalize_newlines(decoded),
        line_ending,
        raw.endswith((b"\r\n", b"\n", b"\r")),
    )


def _write_document(document: _TextDocument, text: str) -> None:
    if document.had_trailing_newline:
        normalized = text if text.endswith("\n") else f"{text}\n"
    else:
        normalized = text.rstrip("\n")
    document.path.write_bytes(normalized.replace("\n", document.line_ending).encode("utf-8"))


def _require_single_anchor(op_id: str, text: str, anchor: str) -> None:
    occurrence_count = text.count(anchor)
    if occurrence_count != 1:
        raise OpError(
            op_id,
            f"anchor occurred {occurrence_count} times, expected exactly 1",
        )


def _insert_after(text: str, anchor: str, insertion: str) -> str:
    anchor_end = text.index(anchor) + len(anchor)
    prefix = text[:anchor_end]
    suffix = text[anchor_end:]
    leading_separator = "" if prefix.endswith("\n") or insertion.startswith("\n") else "\n"
    inserted = f"{prefix}{leading_separator}{insertion}"
    trailing_separator = "" if inserted.endswith("\n") or suffix.startswith("\n") else "\n"
    return f"{inserted}{trailing_separator}{suffix}" if suffix else inserted


def _copy_pack(pack: Path, output: Path) -> None:
    if not pack.is_dir():
        raise PackError(f"pack directory does not exist: {pack}")
    if output.exists():
        raise PackError(f"output path already exists: {output}")
    if output == pack or pack in output.parents:
        raise PackError(f"output path must be outside the pack directory: {output}")

    output.mkdir(parents=True)
    entries = sorted(pack.rglob("*"), key=lambda path: path.relative_to(pack).as_posix())
    for source in entries:
        destination = output / source.relative_to(pack)
        if source.is_dir():
            destination.mkdir()
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)


def apply(pack_dir: str | Path, manifest: Manifest, out_dir: str | Path) -> None:
    """Copy a pack byte-for-byte and apply manifest operations in order."""
    pack = Path(pack_dir).resolve()
    output = Path(out_dir).resolve()
    _copy_pack(pack, output)

    for op in manifest.ops:
        target = output / op.target
        match op:
            case ReplaceOnceOp():
                if not target.is_file():
                    raise OpError(op.id, f"target does not exist: {op.target}")
                document = _read_document(target, op.id)
                anchor = _normalize_newlines(op.anchor)
                _require_single_anchor(op.id, document.text, anchor)
                replacement = _normalize_newlines(op.replacement)
                _write_document(document, document.text.replace(anchor, replacement, 1))
            case InsertAfterOp():
                if not target.is_file():
                    raise OpError(op.id, f"target does not exist: {op.target}")
                document = _read_document(target, op.id)
                anchor = _normalize_newlines(op.anchor)
                _require_single_anchor(op.id, document.text, anchor)
                insertion = _normalize_newlines(op.insertion)
                _write_document(document, _insert_after(document.text, anchor, insertion))
            case CreateFileOp():
                if target.exists():
                    raise OpError(op.id, f"target already exists: {op.target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(op.content.encode("utf-8"))
            case GenerateWorldFoldersOp():
                from patcher.worldgen import generate_world_folders

                generate_world_folders(output, op)
            case RemapDimensionPropertiesOp():
                from patcher.worldgen import remap_dimension_properties

                remap_dimension_properties(output, op)
            case unreachable:
                assert_never(unreachable)


def _anchor_status(occurrence_count: int) -> CheckStatus:
    if occurrence_count == 1:
        return "ok"
    if occurrence_count == 0:
        return "anchor-not-found"
    return "anchor-ambiguous"


def check(pack_dir: str | Path, manifest: Manifest) -> CheckReport:
    """Check every operation against the unmodified input pack."""
    pack = Path(pack_dir).resolve()
    if not pack.is_dir():
        raise PackError(f"pack directory does not exist: {pack}")

    results: list[CheckResult] = []
    for op in manifest.ops:
        target = pack / op.target
        detail: str | None = None
        match op:
            case ReplaceOnceOp() | InsertAfterOp():
                if not target.is_file():
                    status: CheckStatus = "missing-target"
                else:
                    document = _read_document(target, op.id)
                    status = _anchor_status(document.text.count(_normalize_newlines(op.anchor)))
            case CreateFileOp():
                status = "ok"
            case GenerateWorldFoldersOp():
                from patcher.worldgen import validate_generate_world_folders

                source_root = pack / op.source_folder
                if not source_root.is_dir():
                    status = "missing-target"
                else:
                    try:
                        validate_generate_world_folders(pack, op)
                    except OpError as error:
                        status = "content-mismatch"
                        detail = error.detail
                    else:
                        status = "ok"
            case RemapDimensionPropertiesOp():
                from patcher.worldgen import validate_remap_dimension_properties

                if not target.is_file():
                    status = "missing-target"
                else:
                    try:
                        validate_remap_dimension_properties(pack, op)
                    except OpError as error:
                        status = "content-mismatch"
                        detail = error.detail
                    else:
                        status = "ok"
            case unreachable:
                assert_never(unreachable)
        results.append(CheckResult(op.id, status, detail))
    return CheckReport(tuple(results))
