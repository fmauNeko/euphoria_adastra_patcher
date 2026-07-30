from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Final, TypeAlias, assert_never

from patcher.manifest import (
    CreateFileOp,
    GenerateWorldFoldersOp,
    InsertAfterOp,
    Manifest,
    ManifestOp,
    RemapDimensionPropertiesOp,
    ReplaceOnceOp,
    load_manifest,
)


JsonValue: TypeAlias = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)
MAX_PAYLOAD_LINES: Final = 80
IRIS_DIMENSION_PROPERTIES_URL: Final = (
    "https://github.com/IrisShaders/docs/blob/77f47e5/"
    "src/content/docs/current/Reference/Miscellaneous/dimension_properties.mdx"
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


def _relative_path(value: str, field: str) -> str:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value:
        raise DocumentError(f"baseline {field} must be a relative POSIX path: {value!r}")
    return value


def load_baseline(path: str | Path) -> BaselineSnapshot:
    """Parse and validate the JSON baseline used by the generated patch document."""
    try:
        with Path(path).open("rb") as handle:
            raw: JsonValue = json.load(handle)
    except json.JSONDecodeError as error:
        raise DocumentError(f"invalid JSON in baseline {path}: {error}") from error
    if not isinstance(raw, dict):
        raise DocumentError("baseline must be a JSON object")

    pack_name = raw.get("pack_name")
    files = raw.get("files")
    if not isinstance(pack_name, str) or not pack_name.strip():
        raise DocumentError("baseline: 'pack_name' must be a non-empty string")
    if not isinstance(files, list):
        raise DocumentError("baseline: 'files' must be an array")

    entries: list[BaselineFile] = []
    for index, entry in enumerate(files, start=1):
        if not isinstance(entry, dict):
            raise DocumentError(f"baseline: file entry {index} must be an object")
        file_path = entry.get("path")
        sha256 = entry.get("sha256")
        size = entry.get("size")
        if not isinstance(file_path, str) or not isinstance(sha256, str) or not isinstance(size, int):
            raise DocumentError(
                f"baseline: file entry {index} must contain path, sha256, and size",
            )
        entries.append(BaselineFile(_relative_path(file_path, "file path"), sha256, size))

    return BaselineSnapshot(pack_name, tuple(sorted(entries, key=lambda entry: entry.path)))


def _language(target: str) -> str:
    suffix = PurePosixPath(target).suffix.lower()
    if suffix in {".fsh", ".vsh", ".csh", ".glsl"}:
        return "glsl"
    if suffix == ".properties":
        return "properties"
    return "text"


def _code_block(payload: str, language: str, target: str | None = None) -> str:
    lines = payload.splitlines()
    if len(lines) > MAX_PAYLOAD_LINES:
        omitted = len(lines) - MAX_PAYLOAD_LINES
        note = f"... {omitted} more lines, see the generated file"
        if target is not None:
            note = f"{note} `{target}`"
        lines = [*lines[:MAX_PAYLOAD_LINES], note]
    fence = "````" if any("```" in line for line in lines) else "```"
    return "\n".join((f"{fence}{language}", *lines, fence))


def _anchor_excerpt(op: ManifestOp) -> str:
    match op:
        case ReplaceOnceOp(anchor=anchor) | InsertAfterOp(anchor=anchor):
            lines = anchor.splitlines()
            excerpt = lines[0] if len(lines) == 1 else f"{lines[0]}\n...\n{lines[-1]}"
            return _code_block(excerpt, _language(op.target))
        case CreateFileOp():
            return "This is a new file; no textual anchor is used."
        case GenerateWorldFoldersOp():
            return "Structural folder generation; compatibility is not based on one textual anchor."
        case RemapDimensionPropertiesOp():
            return "Structural dimension remapping; compatibility is checked from the target file."
        case unreachable:
            assert_never(unreachable)


def _payload(op: ManifestOp) -> tuple[str, str]:
    match op:
        case ReplaceOnceOp(replacement=replacement):
            return replacement, _language(op.target)
        case InsertAfterOp(insertion=insertion):
            return insertion, _language(op.target)
        case CreateFileOp(content=content):
            return content, _language(op.target)
        case GenerateWorldFoldersOp(folders=folders, source_folder=source_folder):
            folder_lines = [f"source_folder = {source_folder}", "folders:"]
            folder_lines.extend(
                f"  {folder}: {', '.join(defines)}" for folder, defines in folders.items()
            )
            return "\n".join(folder_lines), "text"
        case RemapDimensionPropertiesOp(remove_ids=remove_ids, add_lines=add_lines):
            payload = ["remove_ids:", *(f"  - {item}" for item in remove_ids), "add_lines:"]
            payload.extend(f"  {line}" for line in add_lines)
            return "\n".join(payload), "properties"
        case unreachable:
            assert_never(unreachable)


def render_patches_doc(manifest: Manifest, baseline: BaselineSnapshot) -> str:
    """Render every manifest operation and the baseline snapshot as Markdown."""
    lines = [
        "# Ad Astra patch operations",
        "",
        "> Generated by `python -m patcher document`; do not edit per-operation sections by hand.",
        "> Sources: `patches/manifest.toml` and `patches/baseline.json`.",
        "",
        "## Baseline snapshot",
        "",
        f"- Pack folder: `{baseline.pack_name}`",
        f"- Tracked files: {len(baseline.files)}",
        "",
        "| Path | Size | SHA-256 |",
        "| --- | ---: | --- |",
    ]
    lines.extend(
        f"| `{entry.path}` | {entry.size} | `{entry.sha256}` |" for entry in baseline.files
    )
    lines.extend(
        [
            "",
            "## Operations",
            "",
            "Operations remain in manifest file order.",
            "",
        ],
    )

    for index, op in enumerate(manifest.ops, start=1):
        payload, language = _payload(op)
        lines.extend(
            [
                f"### {index}. `{op.id}`",
                "",
                f"- **Type:** `{op.type}`",
                f"- **Target:** `{op.target}`",
                f"- **Rationale:** {op.rationale}",
                f"- **Science reference:** `{op.science_ref}`",
                "",
                "#### Anchor excerpt",
                "",
                _anchor_excerpt(op),
                "",
                "#### Injected payload",
                "",
                _code_block(payload, language, op.target),
                "",
            ],
        )

    lines.extend(
        [
            "## When a pack update breaks this op",
            "",
            "Use `python -m patcher check --pack \"<new-pack>\"` to inspect each operation. "
            "`missing-target` means the target file moved or was renamed; "
            "`anchor-not-found` means the surrounding code changed; and "
            "`anchor-ambiguous` means new duplicate text appeared.",
            "",
            "Locate the equivalent text in the updated pack, then update the operation's "
            "`anchor` or `target` field in `patches/manifest.toml`. For structural operations, "
            "update the target or operation payload when the corresponding folder or mapping changes.",
            "",
            "After the manifest is repaired, run `python -m patcher baseline --pack \"<new-pack>\" "
            "--write`, `python -m patcher apply --pack \"<new-pack>\"`, "
            "`python -m patcher validate --dist \"dist/<patched-pack>\"`, `python -m pytest -q`, "
            "and `python -m patcher document`.",
            "",
        ],
    )
    return "\n".join(lines)


def render_readme() -> str:
    return f"""# Ad Astra dimension-preset patcher

This patcher copies a pristine Complementary Reimagined + Euphoria Patches shader pack into `dist/` and applies the declarative operations in `patches/manifest.toml`. It adds six Iris custom world folders, routes all eleven Ad Astra dimensions to them, and injects fixed science-derived GLSL presets without modifying the source pack.

## Requirements

- Python 3.11 or newer.
- A pristine supported shader-pack directory beside this repository.
- Iris or Oculus with Iris-style `shaders/dimension.properties` custom-folder support. Iris documents that the folder name can be arbitrary: {IRIS_DIMENSION_PROPERTIES_URL}
- **OptiFine is NOT supported — the arbitrary custom-dimension-folder feature (`dimension.world_moon=...` etc.) is Iris/Oculus-specific.**

## Quickstart

From the repository root, run:

```text
python -m patcher apply
```

The command leaves the original pack untouched and writes the patched shader pack to the relative `dist/` directory. Copy that generated pack into the game's `shaderpacks/` directory, then select it through Iris or Oculus.

## Reproducing a pack update

1. **Drop the new pack version next to the old one.**
   Put the new supported pack directory beside the existing pristine directory; use a relative folder name such as `ComplementaryReimagined_<new-version>/`.
2. **Run `verify-base --pack <new>` to see drift.**
   ```text
   python -m patcher verify-base --pack "<new-pack>"
   ```
3. **Run `check --pack <new>` for per-operation anchor status.**
   ```text
   python -m patcher check --pack "<new-pack>"
   ```
4. **Fix stale anchors in the manifest.**
   Locate the new equivalent text and update the affected `anchor` and/or `target` in `patches/manifest.toml`.
5. **Run `baseline --write`.**
   ```text
   python -m patcher baseline --pack "<new-pack>" --write
   ```
6. **Run `apply` and `validate`.**
   ```text
   python -m patcher apply --pack "<new-pack>" --out "dist/<new-pack> + AdAstra"
   python -m patcher validate --dist "dist/<new-pack> + AdAstra"
   ```
7. **Run `pytest`.**
   ```text
   python -m pytest -q
   ```
8. **Run `document` and commit.**
   ```text
   python -m patcher document
   ```
   Review and commit the manifest, baseline, generated `docs/PATCHES.md`, `README.md`, and tests together.

## Validation and in-game QA

The GLSL validator is structural-only: it checks preprocessor balance, macro coverage, include resolution, and related textual invariants. It does **not** invoke a real GLSL compiler and cannot prove that Minecraft renders every shader path correctly. Follow the human in-game checklist in `docs/INGAME_QA.md` for per-dimension visual checks and the custom-folder directive risk.
"""


def write_documents(
    manifest_path: str | Path,
    baseline_path: str | Path,
    patches_doc_path: str | Path,
    readme_path: str | Path,
) -> None:
    manifest = load_manifest(manifest_path)
    baseline = load_baseline(baseline_path)
    patches_destination = Path(patches_doc_path)
    patches_destination.parent.mkdir(parents=True, exist_ok=True)
    patches_destination.write_text(
        render_patches_doc(manifest, baseline), encoding="utf-8", newline="\n"
    )
    Path(readme_path).write_text(render_readme(), encoding="utf-8", newline="\n")
